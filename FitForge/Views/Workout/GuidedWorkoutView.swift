import SwiftUI
import SwiftData
import UIKit

/// The full-screen guided workout: start set → rest → ready, over and over.
struct GuidedWorkoutView: View {
    @Environment(\.dismiss) private var dismiss
    @Environment(\.scenePhase) private var scenePhase
    @State private var engine: WorkoutEngine
    @State private var confirmExit = false
    @State private var detail: PlannedExercise?

    init(engine: WorkoutEngine) {
        _engine = State(initialValue: engine)
    }

    var body: some View {
        GeometryReader { geometry in
            let isLandscape = geometry.size.width > geometry.size.height

            VStack(spacing: 0) {
                topBar

                if engine.phase == .finished {
                    WorkoutSummaryView(engine: engine) { dismiss() }
                } else {
                    progressHeader
                        .padding(.top, 8)

                    if isLandscape {
                        HStack(spacing: 32) {
                            // Size the ring from the space actually left under the progress bar,
                            // not the whole screen, so it can't spill over the header or off the bottom.
                            GeometryReader { area in
                                mainDisplay(ringSize: landscapeRingSize(in: area.size), showsUpNext: false)
                                    .frame(width: area.size.width, height: area.size.height)
                            }

                            // "Up next" lives in the right column in landscape, next to the reps and rest buttons.
                            VStack(spacing: 16) {
                                if engine.phase == .resting, let current = engine.current {
                                    upNext(current)
                                }
                                controls
                            }
                            .frame(width: min(380, geometry.size.width * 0.42))
                        }
                        .frame(maxHeight: .infinity)
                        .padding(.top, 12)
                    } else {
                        Spacer(minLength: 12)
                        mainDisplay(ringSize: min(geometry.size.width * 0.72, 300))
                        Spacer(minLength: 12)
                        controls
                    }
                }
            }
            .padding()
        }
        .background(alignment: .top) {
            LinearGradient(colors: [Theme.blue.opacity(0.18), .clear], startPoint: .top, endPoint: .center)
                .ignoresSafeArea()
        }
        .animation(.snappy, value: engine.phase)
        .animation(.snappy, value: engine.exerciseIndex)
        .onAppear {
            UIApplication.shared.isIdleTimerDisabled = true
            engine.begin()
        }
        // Load Chip's demos for this workout in the background, from the current exercise on, so each is ready
        // before its exercise comes up (re-runs if an exercise is swapped).
        .task(id: engine.plan.exercises.map(\.exercise.id)) {
            let upcoming = engine.plan.exercises.dropFirst(min(engine.exerciseIndex, engine.plan.exercises.count))
            await Chip3DCache.preload(upcoming.compactMap { Chip3DDemo.forExercise($0.exercise.id) })
        }
        .onDisappear {
            UIApplication.shared.isIdleTimerDisabled = false
            engine.stopTimers()
            engine.commitEffort()
            // The workout screen is closed, so take the card off the lock screen too.
            WorkoutLiveActivity.dismissAll()
        }
        .onChange(of: scenePhase) { _, newPhase in
            if newPhase == .active { engine.reconcile() }
        }
        .confirmationDialog("Leave this workout?", isPresented: $confirmExit, titleVisibility: .visible) {
            Button("End and save what I've done") { engine.endEarly() }
            Button("Discard workout") {
                engine.discard()
                dismiss()
            }
            Button("Keep going", role: .cancel) {}
        }
        .sheet(item: $detail) { planned in
            ExerciseDetailView(planned: planned)
        }
    }

    // MARK: - Top

    private var topBar: some View {
        HStack {
            if engine.phase != .finished {
                circleButton("xmark") { confirmExit = true }
            }
            Spacer()
            VStack(spacing: 0) {
                Text(engine.plan.day.title)
                    .font(.headline)
                if engine.phase != .finished {
                    Text(engine.startedAt, style: .timer)
                        .font(.subheadline.monospacedDigit())
                        .foregroundStyle(.secondary)
                    if engine.watch.isConnected {
                        HStack(spacing: 8) {
                            Label(engine.watch.heartRate.map { "\(Int($0))" } ?? "—", systemImage: "heart.fill")
                                .symbolEffect(.pulse, isActive: engine.watch.heartRate != nil)
                            Label("\(Int(engine.watch.activeCalories)) cal", systemImage: "flame.fill")
                        }
                        .font(.caption.weight(.semibold).monospacedDigit())
                        .foregroundStyle(Theme.green)
                        .transition(.opacity)
                    }
                }
            }
            Spacer()
            if engine.phase != .finished {
                HStack(spacing: 8) {
                    circleButton(engine.voiceEnabled ? "speaker.wave.2.fill" : "speaker.slash.fill") {
                        engine.toggleVoice()
                    }
                    circleButton(engine.isPaused ? "play.fill" : "pause.fill") {
                        engine.togglePause()
                    }
                }
            }
        }
    }

    private var progressHeader: some View {
        VStack(spacing: 6) {
            HStack {
                Text("Exercise \(min(engine.exerciseIndex + 1, engine.plan.exercises.count)) of \(engine.plan.exercises.count)")
                Spacer()
                Text("\(engine.results.count) / \(engine.totalSets) sets")
                    .monospacedDigit()
            }
            .font(.caption.weight(.semibold))
            .foregroundStyle(.secondary)

            ProgressView(value: engine.progress)
                .tint(Theme.green)
        }
    }

    // MARK: - Main display

    /// Ring size for landscape: fits the left area, leaving room for the ring's thick stroke
    /// and, during a timed hold, the exercise name under it.
    private func landscapeRingSize(in area: CGSize) -> CGFloat {
        let strokeRoom: CGFloat = 24
        let nameRoom: CGFloat = engine.phase == .working ? 56 : 0
        let fit = min(area.height - strokeRoom - nameRoom, area.width - strokeRoom)
        return max(140, min(fit, 280))
    }

    @ViewBuilder
    private func mainDisplay(ringSize: CGFloat, showsUpNext: Bool = true) -> some View {
        if let current = engine.current {
            switch engine.phase {
            case .notStarted, .ready:
                readyDisplay(current)
            case .working:
                if current.exercise.measure == .time {
                    VStack(spacing: 16) {
                        TimerRing(engine: engine, label: current.exercise.isUnilateral ? "Each side" : "Hold", size: ringSize)
                        Text(current.exercise.name)
                            .font(.title2.weight(.bold))
                            .multilineTextAlignment(.center)
                    }
                } else {
                    workingRepsDisplay(current)
                }
            case .resting:
                if showsUpNext, engine.isStartOfExercise, let demo = Chip3DDemo.forExercise(current.exercise.id) {
                    // A new exercise is next: Chip previews it under the countdown, with a smaller ring.
                    // If that doesn't fit the screen, fall back to the usual layout.
                    ViewThatFits(in: .vertical) {
                        VStack(spacing: 12) {
                            TimerRing(engine: engine, label: "Rest", size: ringSize * 0.72)
                            upNext(current)
                            Chip3DView(demo: demo)
                                .frame(width: 220, height: 176)
                                .id(demo)
                        }
                        VStack(spacing: 16) {
                            TimerRing(engine: engine, label: "Rest", size: ringSize)
                            upNext(current)
                        }
                    }
                } else {
                    VStack(spacing: 16) {
                        TimerRing(engine: engine, label: "Rest", size: ringSize)
                        if showsUpNext {
                            upNext(current)
                        }
                    }
                }
            case .finished:
                EmptyView()
            }
        }
    }

    /// Before a set. On the first set of an exercise Chip knows, he demos it above the details
    /// (left out if the screen is too short for both).
    @ViewBuilder
    private func readyDisplay(_ current: PlannedExercise) -> some View {
        if engine.isStartOfExercise, let demo = Chip3DDemo.forExercise(current.exercise.id) {
            ViewThatFits(in: .vertical) {
                VStack(spacing: 12) {
                    Chip3DView(demo: demo)
                        .frame(width: 260, height: 208)
                        .id(demo)
                    readyDetails(current)
                }
                readyDetails(current)
            }
        } else {
            readyDetails(current)
        }
    }

    private func readyDetails(_ current: PlannedExercise) -> some View {
        VStack(spacing: 12) {
            Text("SET \(engine.setIndex + 1) OF \(current.sets)")
                .font(.headline)
                .tracking(2)
                .foregroundStyle(Theme.blue)

            Text(current.exercise.name)
                .font(.system(size: 40, weight: .bold, design: .rounded))
                .multilineTextAlignment(.center)
                .minimumScaleFactor(0.6)

            Text(targetText(current))
                .font(.title2.weight(.semibold))
                .foregroundStyle(.secondary)

            weightPicker

            if current.overload != .none {
                VStack(spacing: 4) {
                    OverloadTag(step: current.overload)
                    Text(current.overload.explanation)
                        .font(.caption)
                        .foregroundStyle(.secondary)
                        .multilineTextAlignment(.center)
                }
            }

            if engine.isStartOfExercise, let cue = current.exercise.cues.first {
                Label(cue, systemImage: "lightbulb.fill")
                    .font(.subheadline)
                    .foregroundStyle(.secondary)
                    .multilineTextAlignment(.center)
                    .padding(.top, 8)
            }

            Button {
                detail = current
            } label: {
                Label("How to do it", systemImage: "info.circle")
                    .font(.subheadline.weight(.semibold))
            }
            .padding(.top, 4)
        }
        .frame(maxWidth: .infinity)
    }

    private func workingRepsDisplay(_ current: PlannedExercise) -> some View {
        VStack(spacing: 12) {
            Text("GO")
                .font(.system(size: 96, weight: .black, design: .rounded))
                .foregroundStyle(Theme.gradient)
            Text(current.exercise.name)
                .font(.title.weight(.bold))
                .multilineTextAlignment(.center)
            Text(targetText(current))
                .font(.title2.weight(.semibold))
                .foregroundStyle(.secondary)
            if current.overload != .none {
                OverloadTag(step: current.overload)
            }
            Text("Set \(engine.setIndex + 1) of \(current.sets)")
                .font(.subheadline)
                .foregroundStyle(.secondary)
        }
        .frame(maxWidth: .infinity)
    }

    private func upNext(_ next: PlannedExercise) -> some View {
        VStack(spacing: 4) {
            Text("UP NEXT")
                .font(.caption.weight(.bold))
                .tracking(2)
                .foregroundStyle(.secondary)
            Text(next.exercise.name)
                .font(.title3.weight(.bold))
            Text("Set \(engine.setIndex + 1) of \(next.sets) · \(targetText(next))")
                .font(.subheadline)
                .foregroundStyle(.secondary)
            weightPicker
                .padding(.top, 4)
        }
        .multilineTextAlignment(.center)
    }

    /// "Use 15 lb" (or "Try 20 lb"), tappable to switch to another pair you own.
    @ViewBuilder
    private var weightPicker: some View {
        if let weight = engine.currentWeight {
            let options = engine.weightOptions
            let isIncrease = engine.current?.isWeightIncrease == true
                && engine.weightOverrides[engine.exerciseIndex] == nil

            VStack(spacing: 4) {
                Menu {
                    ForEach(options, id: \.self) { option in
                        Button {
                            engine.setWeight(option)
                        } label: {
                            if option == weight {
                                Label("\(EquipmentItem.format(option)) lb", systemImage: "checkmark")
                            } else {
                                Text("\(EquipmentItem.format(option)) lb")
                            }
                        }
                    }
                } label: {
                    HStack(spacing: 6) {
                        WeightTag(weight: "\(EquipmentItem.format(weight)) lb", isIncrease: isIncrease)
                        if options.count > 1 {
                            Text("Change")
                                .font(.caption.weight(.semibold))
                                .foregroundStyle(Theme.blue)
                        }
                    }
                }
                .disabled(options.count < 2)

                if isIncrease {
                    Text("Up from last time — you hit every rep. Tap Change if it's too much.")
                        .font(.caption)
                        .foregroundStyle(.secondary)
                        .multilineTextAlignment(.center)
                }
            }
        }
    }

    // MARK: - Controls

    @ViewBuilder
    private var controls: some View {
        VStack(spacing: 12) {
            switch engine.phase {
            case .notStarted, .ready:
                primaryButton("Start set \(engine.setIndex + 1)", systemImage: "play.fill") {
                    engine.startSet()
                }
                skipRow

            case .working:
                if engine.current?.exercise.measure == .time {
                    secondaryButton("Done early", systemImage: "checkmark") { engine.completeSet() }
                } else {
                    primaryButton("Done", systemImage: "checkmark") { engine.completeSet() }
                }
                skipRow

            case .resting:
                repsAdjuster
                HStack(spacing: 10) {
                    secondaryButton("−15s") { engine.adjustRest(by: -15) }
                    primaryButton("Skip rest", systemImage: "forward.fill") { engine.skipRest() }
                    secondaryButton("+15s") { engine.adjustRest(by: 15) }
                }

            case .finished:
                EmptyView()
            }

            if engine.isPaused {
                Text("Paused — tap ▶︎ to resume")
                    .font(.footnote.weight(.semibold))
                    .foregroundStyle(Theme.teal)
            }
        }
        .disabled(engine.isPaused)
    }

    private var skipRow: some View {
        HStack(spacing: 10) {
            secondaryButton("Skip set", systemImage: "forward") { engine.skipSet() }
            secondaryButton("Skip exercise", systemImage: "forward.end") { engine.skipExercise() }
        }
    }

    @ViewBuilder
    private var repsAdjuster: some View {
        if let log = engine.lastRepsLog, log.actualReps != nil {
            RepsAdjuster(log: log, engine: engine)
                .id(log.persistentModelID)
        }
    }

    // MARK: - Buttons

    private func primaryButton(_ title: String, systemImage: String? = nil, action: @escaping () -> Void) -> some View {
        Button(action: action) {
            Group {
                if let systemImage {
                    Label(title, systemImage: systemImage)
                } else {
                    Text(title)
                }
            }
            .font(.title3.weight(.bold))
            .frame(maxWidth: .infinity)
            .frame(height: 60)
        }
        .buttonStyle(.borderedProminent)
        .buttonBorderShape(.capsule)
        .tint(Theme.blue)
    }

    private func secondaryButton(_ title: String, systemImage: String? = nil, action: @escaping () -> Void) -> some View {
        Button(action: action) {
            Group {
                if let systemImage {
                    Label(title, systemImage: systemImage)
                } else {
                    Text(title)
                }
            }
            .font(.headline)
            .lineLimit(1)
            .minimumScaleFactor(0.8)
            .frame(maxWidth: .infinity)
            .frame(height: 50)
        }
        .buttonStyle(.bordered)
        .buttonBorderShape(.capsule)
        .tint(Theme.blue)
    }

    private func circleButton(_ systemImage: String, action: @escaping () -> Void) -> some View {
        Button(action: action) {
            Image(systemName: systemImage)
                .font(.headline)
                .frame(width: 40, height: 40)
        }
        .buttonStyle(.bordered)
        .buttonBorderShape(.circle)
        .tint(.secondary)
    }

    // MARK: - Helpers

    private func targetText(_ planned: PlannedExercise) -> String {
        let perSide = planned.exercise.isUnilateral ? " per side" : ""
        if let seconds = planned.seconds { return "\(seconds) sec\(perSide)" }
        if let reps = planned.reps { return "\(reps.lowerBound)–\(reps.upperBound) reps\(perSide)" }
        return ""
    }
}

/// "Reps you just did" with − and + buttons. The number lives here, so every tap counts and shows
/// right away (fast taps used to read a stale value and get lost); the set is saved once tapping
/// stops for a moment, or when the card goes away. Holding a button repeats it.
private struct RepsAdjuster: View {
    let log: SetLog
    let engine: WorkoutEngine
    @State private var reps = 0
    @State private var saveTask: Task<Void, Never>?

    var body: some View {
        HStack {
            VStack(alignment: .leading, spacing: 2) {
                Text("Reps you just did")
                    .font(.subheadline.weight(.semibold))
                Text(log.exerciseName)
                    .font(.caption)
                    .foregroundStyle(.secondary)
            }
            Spacer()
            stepButton("minus", delta: -1)
            Text("\(reps)")
                .font(.title2.weight(.bold).monospacedDigit())
                .frame(minWidth: 36)
                .contentTransition(.numericText(value: Double(reps)))
                .animation(.snappy(duration: 0.15), value: reps)
            stepButton("plus", delta: 1)
        }
        .cardStyle()
        .sensoryFeedback(.selection, trigger: reps)
        .onAppear { reps = log.actualReps ?? 0 }
        .onDisappear { commit() }
    }

    private func stepButton(_ symbol: String, delta: Int) -> some View {
        Button {
            change(by: delta)
        } label: {
            Image(systemName: symbol)
                .frame(width: 36, height: 36)
        }
        .buttonStyle(.bordered)
        .buttonBorderShape(.circle)
        .buttonRepeatBehavior(.enabled)
    }

    private func change(by delta: Int) {
        reps = min(max(0, reps + delta), 999)
        saveTask?.cancel()
        saveTask = Task {
            try? await Task.sleep(for: .milliseconds(600))
            guard !Task.isCancelled else { return }
            commit()
        }
    }

    private func commit() {
        saveTask?.cancel()
        if log.actualReps != reps { engine.setReps(reps, for: log) }
    }
}
