import Foundation
import HealthKit
import Observation

/// Everything FitForge reads from and writes to Apple Health.
@Observable
final class HealthKitManager {

    struct Reading: Equatable {
        let value: Double
        let date: Date
    }

    private let store = HKHealthStore()

    /// False on devices without Health (e.g. Mac).
    let isAvailable = HKHealthStore.isHealthDataAvailable()

    /// True until the user has been shown the Health permission sheet.
    private(set) var needsAuthorization = true
    private(set) var hasCheckedAuthorization = false

    private(set) var latestWeight: Reading?        // lb
    private(set) var latestBodyFat: Reading?       // percent, e.g. 21.4
    private(set) var latestHeight: Reading?        // inches
    private(set) var birthDate: Date?
    private(set) var isLoading = false
    private(set) var lastError: String?

    // MARK: - Types

    private var readTypes: Set<HKObjectType> {
        [
            HKQuantityType(.bodyMass),
            HKQuantityType(.bodyFatPercentage),
            HKQuantityType(.leanBodyMass),
            HKQuantityType(.bodyMassIndex),
            HKQuantityType(.height),
            HKQuantityType(.heartRate),
            HKCharacteristicType(.dateOfBirth),
            HKObjectType.workoutType()
        ]
    }

    private var shareTypes: Set<HKSampleType> {
        [
            HKObjectType.workoutType(),
            HKQuantityType(.activeEnergyBurned),
            HKQuantityType(.workoutEffortScore)
        ]
    }

    // MARK: - Authorization

    /// Checks whether the permission sheet still needs to be shown.
    /// (For privacy, iOS never tells apps whether *read* access was granted —
    /// only whether the user has been asked.)
    func checkAuthorization() async {
        guard isAvailable else { return }
        do {
            let status = try await store.statusForAuthorizationRequest(toShare: shareTypes, read: readTypes)
            needsAuthorization = (status == .shouldRequest)
        } catch {
            lastError = error.localizedDescription
        }
        hasCheckedAuthorization = true
    }

    /// Shows the Health permission sheet, then loads the latest data.
    func requestAuthorization() async {
        guard isAvailable else { return }
        do {
            try await store.requestAuthorization(toShare: shareTypes, read: readTypes)
            needsAuthorization = false
            await refresh()
        } catch {
            lastError = error.localizedDescription
        }
    }

    // MARK: - Reading

    /// Loads the most recent body stats from Health.
    func refresh() async {
        await checkAuthorizationIfNeeded()
        guard isAvailable, !needsAuthorization else { return }
        isLoading = true
        defer { isLoading = false }
        lastError = nil

        latestWeight = await latestSample(.bodyMass, unit: .pound())
        latestBodyFat = await latestSample(.bodyFatPercentage, unit: .percent())
            .map { Reading(value: $0.value * 100, date: $0.date) }   // Health stores 0.214 for 21.4%
        latestHeight = await latestSample(.height, unit: .inch())
        birthDate = readBirthDate()
    }

    private func latestSample(_ identifier: HKQuantityTypeIdentifier, unit: HKUnit) async -> Reading? {
        let descriptor = HKSampleQueryDescriptor(
            predicates: [.quantitySample(type: HKQuantityType(identifier))],
            sortDescriptors: [SortDescriptor(\.endDate, order: .reverse)],
            limit: 1
        )
        do {
            guard let sample = try await descriptor.result(for: store).first else { return nil }
            return Reading(value: sample.quantity.doubleValue(for: unit), date: sample.endDate)
        } catch {
            lastError = error.localizedDescription
            return nil
        }
    }

    private func readBirthDate() -> Date? {
        guard let components = try? store.dateOfBirthComponents() else { return nil }
        return Calendar.current.date(from: components)
    }

    // MARK: - History

    /// Weight readings (lb) since a date, oldest first, one per day (the latest that day).
    func weightHistory(since start: Date) async -> [Reading] {
        await history(.bodyMass, unit: .pound(), since: start)
    }

    /// Body fat readings (percent, e.g. 21.4) since a date, oldest first, one per day.
    func bodyFatHistory(since start: Date) async -> [Reading] {
        await history(.bodyFatPercentage, unit: .percent(), since: start)
            .map { Reading(value: $0.value * 100, date: $0.date) }
    }

    /// Makes sure the permission check has run before reading. Without this, a screen that loads
    /// before any other (e.g. History right after launch) would get nothing back.
    private func checkAuthorizationIfNeeded() async {
        if !hasCheckedAuthorization { await checkAuthorization() }
    }

    private func history(_ identifier: HKQuantityTypeIdentifier, unit: HKUnit, since start: Date) async -> [Reading] {
        await checkAuthorizationIfNeeded()
        guard isAvailable, !needsAuthorization else { return [] }
        let predicate = HKQuery.predicateForSamples(withStart: start, end: nil)
        let descriptor = HKSampleQueryDescriptor(
            predicates: [.quantitySample(type: HKQuantityType(identifier), predicate: predicate)],
            sortDescriptors: [SortDescriptor(\.endDate, order: .forward)]
        )
        do {
            let samples = try await descriptor.result(for: store)
            let readings = samples.map { Reading(value: $0.quantity.doubleValue(for: unit), date: $0.endDate) }
            return Self.onePerDay(readings)
        } catch {
            lastError = error.localizedDescription
            return []
        }
    }

    /// Keeps the last reading of each day, so repeat weigh-ins don't clutter the charts.
    private static func onePerDay(_ readings: [Reading]) -> [Reading] {
        var byDay: [Date: Reading] = [:]
        for reading in readings {
            byDay[Calendar.current.startOfDay(for: reading.date)] = reading
        }
        return byDay.values.sorted { $0.date < $1.date }
    }

    // MARK: - Heart rate

    /// Heart rate readings (beats per minute) recorded between two times, e.g. by an Apple Watch.
    func heartRates(from start: Date, to end: Date) async -> [Double] {
        await checkAuthorizationIfNeeded()
        guard isAvailable, !needsAuthorization else { return [] }
        let predicate = HKQuery.predicateForSamples(withStart: start, end: end, options: .strictStartDate)
        let descriptor = HKSampleQueryDescriptor(
            predicates: [.quantitySample(type: HKQuantityType(.heartRate), predicate: predicate)],
            sortDescriptors: [SortDescriptor(\.startDate, order: .forward)]
        )
        let unit = HKUnit.count().unitDivided(by: .minute())
        do {
            return try await descriptor.result(for: store).map { $0.quantity.doubleValue(for: unit) }
        } catch {
            lastError = error.localizedDescription
            return []
        }
    }

    // MARK: - Writing

    /// Saves a finished strength workout to Apple Health, with estimated active calories if given.
    ///
    /// The calories are saved as FitForge active-energy data for the workout's time window.
    /// If an Apple Watch also recorded active energy then, Health's data source priority
    /// (Watch first by default) means the same minutes aren't counted twice in your totals.
    @discardableResult
    func saveStrengthWorkout(start: Date, end: Date, activeCalories: Double? = nil) async throws -> HKWorkout? {
        guard isAvailable else { return nil }
        let configuration = HKWorkoutConfiguration()
        configuration.activityType = .traditionalStrengthTraining
        configuration.locationType = .indoor

        let builder = HKWorkoutBuilder(healthStore: store, configuration: configuration, device: .local())
        try await builder.beginCollection(at: start)

        if let activeCalories, activeCalories > 0 {
            let sample = HKQuantitySample(
                type: HKQuantityType(.activeEnergyBurned),
                quantity: HKQuantity(unit: .kilocalorie(), doubleValue: activeCalories),
                start: start,
                end: end
            )
            try await builder.addSamples([sample])
        }

        try await builder.endCollection(at: end)
        return try await builder.finishWorkout()
    }

    /// Finds a strength workout saved around this time (e.g. by the Apple Watch).
    func strengthWorkout(near start: Date, end: Date) async -> HKWorkout? {
        await checkAuthorizationIfNeeded()
        guard isAvailable, !needsAuthorization else { return nil }
        let predicate = HKQuery.predicateForSamples(
            withStart: start.addingTimeInterval(-120),
            end: end.addingTimeInterval(600)
        )
        let descriptor = HKSampleQueryDescriptor(
            predicates: [.workout(predicate)],
            sortDescriptors: [SortDescriptor(\.endDate, order: .reverse)],
            limit: 5
        )
        let workouts = (try? await descriptor.result(for: store)) ?? []
        return workouts.first { $0.workoutActivityType == .traditionalStrengthTraining }
    }

    /// Saves a 1–10 effort rating and attaches it to the workout (the Fitness app's "Effort").
    func saveEffort(_ score: Int, for workout: HKWorkout) async throws {
        guard isAvailable else { return }
        let sample = HKQuantitySample(
            type: HKQuantityType(.workoutEffortScore),
            quantity: HKQuantity(unit: .appleEffortScore(), doubleValue: Double(min(max(score, 1), 10))),
            start: workout.startDate,
            end: workout.endDate
        )
        try await store.relateWorkoutEffortSample(sample, with: workout, activity: nil)
    }
}

// MARK: - Everyday activity (for the progress report)

extension HealthKitManager {

    /// A workout recorded by something other than FitForge (a walk with the Watch, a run, a bike ride…).
    struct OtherWorkout {
        let start: Date
        let name: String
        let minutes: Double
        let calories: Double?
        let distanceKm: Double?
    }

    /// One day of everyday activity. Any value can be missing (e.g. no Watch worn that day).
    struct DayActivity {
        let day: Date
        var activeCalories: Double?
        var steps: Double?
        var exerciseMinutes: Double?
        var restingHeartRate: Double?
        var cardioFitness: Double?
        /// Nil when there's no Move ring for the day.
        var closedMoveRing: Bool?
    }

    struct ActivityData {
        let workouts: [OtherWorkout]
        /// Oldest first.
        let days: [DayActivity]
    }

    /// Extra read access for the report's activity section. Asked for separately (and only when
    /// making a report), so adding it never makes the main permissions look "not asked yet".
    private var activityReadTypes: Set<HKObjectType> {
        [
            HKQuantityType(.activeEnergyBurned),
            HKQuantityType(.stepCount),
            HKQuantityType(.appleExerciseTime),
            HKQuantityType(.distanceWalkingRunning),
            HKQuantityType(.distanceCycling),
            HKQuantityType(.distanceSwimming),
            HKQuantityType(.restingHeartRate),
            HKQuantityType(.vo2Max),
            HKObjectType.activitySummaryType(),
            HKObjectType.workoutType()
        ]
    }

    /// Shows the Health permission sheet for activity data, if it hasn't been answered yet.
    func requestActivityAccess() async {
        guard isAvailable else { return }
        try? await store.requestAuthorization(toShare: [], read: activityReadTypes)
    }

    /// Other workouts and day-by-day activity between two dates.
    func activity(from start: Date, to end: Date) async -> ActivityData {
        guard isAvailable else { return ActivityData(workouts: [], days: []) }

        let workouts = await otherWorkouts(from: start, to: end)
        let calories = await daily(.activeEnergyBurned, sum: true, unit: .kilocalorie(), from: start, to: end)
        let steps = await daily(.stepCount, sum: true, unit: .count(), from: start, to: end)
        let exercise = await daily(.appleExerciseTime, sum: true, unit: .minute(), from: start, to: end)
        let resting = await daily(.restingHeartRate, sum: false, unit: .count().unitDivided(by: .minute()), from: start, to: end)
        let vo2Unit = HKUnit.literUnit(with: .milli).unitDivided(by: HKUnit.gramUnit(with: .kilo).unitMultiplied(by: .minute()))
        let cardio = await daily(.vo2Max, sum: false, unit: vo2Unit, from: start, to: end)
        let rings = await moveRings(from: start, to: end)

        let allDays = Set(calories.keys).union(steps.keys).union(exercise.keys)
            .union(resting.keys).union(cardio.keys).union(rings.keys)
        let days = allDays.sorted().map { day in
            DayActivity(
                day: day,
                activeCalories: calories[day],
                steps: steps[day],
                exerciseMinutes: exercise[day],
                restingHeartRate: resting[day],
                cardioFitness: cardio[day],
                closedMoveRing: rings[day]
            )
        }
        return ActivityData(workouts: workouts, days: days)
    }

    /// Workouts from other apps and the Watch's Workout app. FitForge's own are left out,
    /// since the report already lists them.
    private func otherWorkouts(from start: Date, to end: Date) async -> [OtherWorkout] {
        let predicate = HKQuery.predicateForSamples(withStart: start, end: end)
        let descriptor = HKSampleQueryDescriptor(
            predicates: [.workout(predicate)],
            sortDescriptors: [SortDescriptor(\.startDate, order: .forward)]
        )
        let workouts = (try? await descriptor.result(for: store)) ?? []
        return workouts
            .filter { !$0.sourceRevision.source.bundleIdentifier.localizedCaseInsensitiveContains("fitforge") }
            .map { workout in
                let calories = workout.statistics(for: HKQuantityType(.activeEnergyBurned))?
                    .sumQuantity()?.doubleValue(for: .kilocalorie())
                let distances: [HKQuantityTypeIdentifier] = [.distanceWalkingRunning, .distanceCycling, .distanceSwimming]
                let meters = distances.lazy
                    .compactMap { workout.statistics(for: HKQuantityType($0))?.sumQuantity()?.doubleValue(for: .meter()) }
                    .first
                return OtherWorkout(
                    start: workout.startDate,
                    name: Self.name(of: workout.workoutActivityType),
                    minutes: workout.duration / 60,
                    calories: calories,
                    distanceKm: meters.flatMap { $0 > 0 ? $0 / 1000 : nil }
                )
            }
    }

    /// One value per day: the day's total (sum) or average.
    private func daily(_ identifier: HKQuantityTypeIdentifier, sum: Bool, unit: HKUnit,
                       from start: Date, to end: Date) async -> [Date: Double] {
        let calendar = Calendar.current
        let predicate = HKQuery.predicateForSamples(withStart: start, end: end)
        let descriptor = HKStatisticsCollectionQueryDescriptor(
            predicate: .quantitySample(type: HKQuantityType(identifier), predicate: predicate),
            options: sum ? .cumulativeSum : .discreteAverage,
            anchorDate: calendar.startOfDay(for: start),
            intervalComponents: DateComponents(day: 1)
        )
        guard let collection = try? await descriptor.result(for: store) else { return [:] }
        var values: [Date: Double] = [:]
        for statistics in collection.statistics() {
            let quantity = sum ? statistics.sumQuantity() : statistics.averageQuantity()
            if let quantity {
                values[calendar.startOfDay(for: statistics.startDate)] = quantity.doubleValue(for: unit)
            }
        }
        return values
    }

    /// Whether the Move ring was closed, by day.
    private func moveRings(from start: Date, to end: Date) async -> [Date: Bool] {
        let calendar = Calendar.current
        var startComponents = calendar.dateComponents([.era, .year, .month, .day], from: start)
        startComponents.calendar = calendar
        var endComponents = calendar.dateComponents([.era, .year, .month, .day], from: end)
        endComponents.calendar = calendar
        let predicate = HKQuery.predicate(forActivitySummariesBetweenStart: startComponents, end: endComponents)

        return await withCheckedContinuation { continuation in
            let query = HKActivitySummaryQuery(predicate: predicate) { @Sendable _, summaries, _ in
                var result: [Date: Bool] = [:]
                for summary in summaries ?? [] {
                    guard let day = calendar.date(from: summary.dateComponents(for: calendar)) else { continue }
                    let goal = summary.activeEnergyBurnedGoal.doubleValue(for: .kilocalorie())
                    let burned = summary.activeEnergyBurned.doubleValue(for: .kilocalorie())
                    if goal > 0 { result[calendar.startOfDay(for: day)] = burned >= goal }
                }
                continuation.resume(returning: result)
            }
            store.execute(query)
        }
    }

    /// e.g. "Walk", "Run", "Bike ride".
    private static func name(of type: HKWorkoutActivityType) -> String {
        switch type {
        case .walking: "Walk"
        case .running: "Run"
        case .cycling: "Bike ride"
        case .hiking: "Hike"
        case .swimming: "Swim"
        case .elliptical: "Elliptical"
        case .rowing: "Rowing"
        case .stairClimbing, .stairs: "Stairs"
        case .yoga: "Yoga"
        case .pilates: "Pilates"
        case .flexibility: "Stretching"
        case .coreTraining: "Core training"
        case .traditionalStrengthTraining: "Strength training"
        case .functionalStrengthTraining: "Functional strength"
        case .highIntensityIntervalTraining: "HIIT"
        case .mixedCardio: "Mixed cardio"
        case .cardioDance, .socialDance: "Dance"
        case .cooldown: "Cooldown"
        default: "Other workout"
        }
    }
}
