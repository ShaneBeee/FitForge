import Foundation
import HealthKit
import WatchConnectivity
import WatchKit
import Observation

/// Runs the Apple Watch side of a FitForge workout: a real HealthKit workout session
/// (live heart rate + Apple-measured calories), reporting to the iPhone over WatchConnectivity.
@Observable
final class WorkoutManager: NSObject, HKWorkoutSessionDelegate, HKLiveWorkoutBuilderDelegate, WCSessionDelegate {

    static let shared = WorkoutManager()

    private(set) var isRunning = false
    private(set) var startDate: Date?
    /// Latest heart rate (beats per minute).
    private(set) var heartRate: Double?
    /// Active calories so far.
    private(set) var activeCalories: Double = 0
    /// The workout as the iPhone sees it (exercise, set, rest countdown), for the control screen.
    private(set) var phoneState: WatchWorkoutState?

    @ObservationIgnored private let store = HKHealthStore()
    @ObservationIgnored private var session: HKWorkoutSession?
    @ObservationIgnored private var builder: HKLiveWorkoutBuilder?
    @ObservationIgnored private var shouldDiscard = false
    @ObservationIgnored private var restAlertTask: Task<Void, Never>?
    @ObservationIgnored private var alertedTimerEnd: Date?
    @ObservationIgnored private var handshakeTask: Task<Void, Never>?

    private override init() {
        super.init()
        if WCSession.isSupported() {
            WCSession.default.delegate = self
            WCSession.default.activate()
        }
    }

    // MARK: - Permissions

    func requestAuthorization() async {
        guard HKHealthStore.isHealthDataAvailable() else { return }
        // The iPhone app shares these permissions. Asking for everything it saves (active energy
        // too) means re-approving after an update covers both apps, so the phone doesn't ask again.
        let share: Set<HKSampleType> = [
            HKObjectType.workoutType(),
            HKQuantityType(.activeEnergyBurned),
            HKQuantityType(.workoutEffortScore)
        ]
        let read: Set<HKObjectType> = [
            HKQuantityType(.heartRate),
            HKQuantityType(.activeEnergyBurned),
            HKObjectType.workoutType()
        ]
        try? await store.requestAuthorization(toShare: share, read: read)
    }

    // MARK: - Starting and ending

    /// Starts a workout session (called when the iPhone launches the Watch app for a workout).
    func start(with configuration: HKWorkoutConfiguration) async {
        guard session == nil else { return }
        await requestAuthorization()

        do {
            let session = try HKWorkoutSession(healthStore: store, configuration: configuration)
            let builder = session.associatedWorkoutBuilder()
            builder.dataSource = HKLiveWorkoutDataSource(healthStore: store, workoutConfiguration: configuration)
            session.delegate = self
            builder.delegate = self
            self.session = session
            self.builder = builder

            let start = Date()
            session.startActivity(with: start)
            try await builder.beginCollection(at: start)

            startDate = start
            isRunning = true
            send(.started)
            keepSayingHello()
        } catch {
            reset()
        }
    }

    /// Ends the session. The workout is saved to Apple Health unless it's being discarded.
    func end(discard: Bool) {
        shouldDiscard = discard
        session?.end()
    }

    /// The first "I'm here" can be missed (the phone wasn't reachable at that moment), so keep
    /// sending it every 2 seconds, for up to 30 seconds, until the phone sends the workout state.
    private func keepSayingHello() {
        handshakeTask?.cancel()
        handshakeTask = Task { [weak self] in
            for _ in 0..<15 {
                try? await Task.sleep(for: .seconds(2))
                guard !Task.isCancelled, let self, self.isRunning, self.phoneState == nil else { return }
                self.send(.started)
            }
        }
    }

    /// Sends a button press to the iPhone, which runs the workout.
    /// Corrects the reps of the set just finished (on the phone, which sends the new state back).
    func sendReps(_ reps: Int) {
        send(.setReps(reps))
    }

    func sendCommand(_ command: WatchCommand) {
        WKInterfaceDevice.current().play(.click)
        send(.command(command))
    }

    // MARK: - Internals

    private func finishCollection(at date: Date) async {
        guard let builder else {
            reset()
            return
        }
        do {
            try await builder.endCollection(at: date)
            if shouldDiscard {
                builder.discardWorkout()
            } else {
                _ = try await builder.finishWorkout()
            }
        } catch {
            // Nothing more we can do; the session is over either way.
        }
        send(.stopped)
        reset()
    }

    private func reset() {
        session = nil
        builder = nil
        isRunning = false
        startDate = nil
        heartRate = nil
        activeCalories = 0
        shouldDiscard = false
        phoneState = nil
        restAlertTask?.cancel()
        restAlertTask = nil
        alertedTimerEnd = nil
        handshakeTask?.cancel()
        handshakeTask = nil
    }

    private func update(heartRate: Double?, calories: Double?) {
        if let heartRate { self.heartRate = heartRate }
        if let calories { activeCalories = calories }
        send(.metrics(heartRate: self.heartRate, activeCalories: activeCalories))
    }

    private func send(_ message: WatchMessage) {
        guard WCSession.isSupported(),
              WCSession.default.activationState == .activated,
              WCSession.default.isReachable,
              let data = message.encoded()
        else { return }
        WCSession.default.sendMessageData(data, replyHandler: nil) { _ in }
    }

    private func handle(_ message: WatchMessage) {
        switch message {
        case .state(let state): receive(state)
        case .end: end(discard: false)
        case .discard: end(discard: true)
        case .started, .metrics, .stopped, .command, .setReps: break   // only sent watch → phone
        }
    }

    /// A new snapshot from the phone: show it, and tap the wrist at the key moments.
    private func receive(_ state: WatchWorkoutState) {
        let previous = phoneState
        phoneState = state

        if previous?.phase != state.phase || previous?.title != state.title {
            switch state.phase {
            case .ready where previous?.phase == .resting:
                // Skip if the Watch already tapped when the countdown hit zero.
                if alertedTimerEnd != previous?.timerEnd {
                    WKInterfaceDevice.current().play(.notification)
                }
            case .working:
                WKInterfaceDevice.current().play(.start)
            case .finished:
                WKInterfaceDevice.current().play(.success)
            default:
                break
            }
        }

        scheduleRestAlert(for: state)
    }

    /// Taps the wrist the moment rest (or a timed set) runs out, even before the phone says so.
    /// How many seconds before the end of rest (or a timed set) the wrist ticks start.
    static let countdownTicks = 5

    private func scheduleRestAlert(for state: WatchWorkoutState) {
        restAlertTask?.cancel()
        guard !state.isPaused,
              state.phase == .resting || state.phase == .working,
              let end = state.timerEnd, end > .now
        else { return }

        restAlertTask = Task { [weak self] in
            // A light tick at 5, 4, 3, 2 and 1 seconds left, then the stronger tap at zero. Any new state from the
            // phone (±15 s, pause, skip) cancels this and schedules again from the new end time.
            for secondsLeft in stride(from: Self.countdownTicks, through: 1, by: -1) {
                let at = end.addingTimeInterval(-Double(secondsLeft))
                guard at > .now else { continue }   // already past this tick (e.g. 15 s were removed late)
                try? await Task.sleep(for: .seconds(at.timeIntervalSinceNow))
                guard !Task.isCancelled, let self, self.phoneState?.timerEnd == end else { return }
                WKInterfaceDevice.current().play(.click)
            }
            try? await Task.sleep(for: .seconds(max(0, end.timeIntervalSinceNow)))
            guard !Task.isCancelled, let self, self.phoneState?.timerEnd == end else { return }
            self.alertedTimerEnd = end
            WKInterfaceDevice.current().play(.notification)
        }
    }

    // MARK: - HKWorkoutSessionDelegate

    nonisolated func workoutSession(_ workoutSession: HKWorkoutSession,
                                    didChangeTo toState: HKWorkoutSessionState,
                                    from fromState: HKWorkoutSessionState,
                                    date: Date) {
        guard toState == .ended else { return }
        Task { @MainActor in await self.finishCollection(at: date) }
    }

    nonisolated func workoutSession(_ workoutSession: HKWorkoutSession, didFailWithError error: Error) {
        Task { @MainActor in self.reset() }
    }

    // MARK: - HKLiveWorkoutBuilderDelegate

    nonisolated func workoutBuilderDidCollectEvent(_ workoutBuilder: HKLiveWorkoutBuilder) {}

    nonisolated func workoutBuilder(_ workoutBuilder: HKLiveWorkoutBuilder, didCollectDataOf collectedTypes: Set<HKSampleType>) {
        let heartRateUnit = HKUnit.count().unitDivided(by: .minute())
        let heartRate = workoutBuilder.statistics(for: HKQuantityType(.heartRate))?
            .mostRecentQuantity()?.doubleValue(for: heartRateUnit)
        let calories = workoutBuilder.statistics(for: HKQuantityType(.activeEnergyBurned))?
            .sumQuantity()?.doubleValue(for: .kilocalorie())
        Task { @MainActor in self.update(heartRate: heartRate, calories: calories) }
    }

    // MARK: - WCSessionDelegate

    nonisolated func session(_ session: WCSession, activationDidCompleteWith activationState: WCSessionActivationState, error: Error?) {}

    /// The phone just became reachable: if it hasn't sent the workout yet, say hello again right away.
    nonisolated func sessionReachabilityDidChange(_ session: WCSession) {
        guard session.isReachable else { return }
        Task { @MainActor in
            if self.isRunning, self.phoneState == nil { self.send(.started) }
        }
    }

    nonisolated func session(_ session: WCSession, didReceiveMessageData messageData: Data) {
        guard let message = WatchMessage.decode(messageData) else { return }
        Task { @MainActor in self.handle(message) }
    }
}
