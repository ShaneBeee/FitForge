import Foundation

/// Chooses which dumbbells (or kettlebell) to use for each exercise, when to move up,
/// and when the user has outgrown the heaviest weight they own.
///
/// - First time: heaviest weight for big leg/hip movements, a middle one for presses and rows,
///   the lightest for small muscles (raises, curls, flys).
/// - After that: the weight used last time, or the next one up if every set last time
///   reached the top of the rep range (or the full time). This is "double progression".
/// - Outgrown: the top of the range with the *heaviest* weight owned, two workouts in a row.
///   The exercise then climbs the overload ladder instead (see `OverloadStep`): higher reps, then a
///   slow 3-second lowering, then a pause at the hardest point, then an extra set. Each step moves up
///   after a workout where every set reached the top of that step's reps. It shows up in
///   "What to get next", and the ladder starts over as soon as a heavier weight is available.
enum WeightProgression {

    /// How an exercise was done with a weight in one workout.
    struct Use {
        let weight: Double
        /// Every set reached the top of its target.
        let hitTop: Bool
        /// The overload step it was done at.
        var step: OverloadStep = .none
    }

    struct Suggestion {
        let weight: Double
        /// A step up from last time.
        let isIncrease: Bool
        /// Ready for more, but there's no heavier weight to use.
        let isOutgrown: Bool
        /// How to make it harder without more weight (none unless outgrown).
        var overload: OverloadStep = .none
    }

    /// The two most recent weighted uses of each exercise (newest first), keyed by exercise ID.
    static func recentUses(in history: [WorkoutSession]) -> [String: [Use]] {
        var result: [String: [Use]] = [:]
        for session in history.sorted(by: { $0.startDate > $1.startDate }) {
            let sets = (session.sets ?? []).filter { !$0.wasSkipped && $0.weightLbs != nil }
            for (exerciseID, exerciseSets) in Dictionary(grouping: sets, by: \.exerciseID)
            where (result[exerciseID]?.count ?? 0) < 2 {
                guard let weight = exerciseSets.compactMap(\.weightLbs).max() else { continue }
                // Two or more sets, all at the top of the range.
                let hitTop = exerciseSets.count >= 2 && exerciseSets.allSatisfy(\.hitTarget)
                let step = OverloadStep(rawValue: exerciseSets.map(\.overloadStepRaw).max() ?? 0) ?? .none
                result[exerciseID, default: []].append(Use(weight: weight, hitTop: hitTop, step: step))
            }
        }
        return result
    }

    /// The weights the user owns that suit an exercise, lightest first.
    static func options(for exercise: Exercise, profile: UserProfile) -> [Double] {
        guard let kind = exercise.equipment.first(where: \.hasWeight) else { return [] }
        var options = profile.availableWeights(for: kind)
        if let range = exercise.weightRange {
            options = options.filter { range.contains($0) }
        }
        return options
    }

    /// The weight to use for an exercise, or nil if it doesn't use one (or the weight is unknown).
    static func suggestion(for exercise: Exercise, profile: UserProfile, uses: [Use]?) -> Suggestion? {
        let options = options(for: exercise, profile: profile)
        guard !options.isEmpty else { return nil }

        if let uses, let last = uses.first {
            // Closest weight they still have to what they used last time.
            let current = options.min { abs($0 - last.weight) < abs($1 - last.weight) } ?? options[0]
            let heavier = options.first { $0 > current }

            // Knee caution: lunges and split squats keep their weight (no automatic increases).
            if profile.jointCautions.contains(.knees), exercise.pattern == .lunge {
                return Suggestion(weight: current, isIncrease: false, isOutgrown: false)
            }
            if last.hitTop, let heavier {
                return Suggestion(weight: heavier, isIncrease: true, isOutgrown: false)
            }
            // A heavier weight is there (new dumbbells): back to plain sets, the ladder starts over.
            guard heavier == nil else { return Suggestion(weight: current, isIncrease: false, isOutgrown: false) }

            let lastStep = last.weight >= current ? last.step : .none
            let step: OverloadStep
            if lastStep == .none {
                // Top of the range with the heaviest weight, twice in a row: start the ladder.
                let outgrown = uses.count >= 2 && uses.prefix(2).allSatisfy { $0.hitTop && $0.weight >= current && $0.step == .none }
                step = outgrown ? .moreReps : .none
            } else {
                // Every set at the top of this step's reps last time: next step (the last one stays).
                step = last.hitTop ? lastStep.next : lastStep
            }
            return Suggestion(weight: current, isIncrease: false, isOutgrown: step != .none, overload: step)
        }

        let weight: Double = switch role(for: exercise.pattern) {
        case .heavy: options[options.count - 1]
        case .medium: options[(options.count - 1) / 2]
        case .light: options[0]
        }
        return Suggestion(weight: weight, isIncrease: false, isOutgrown: false)
    }

    /// Exercises the user has outgrown their heaviest weight on, with that weight.
    static func outgrown(for profile: UserProfile, history: [WorkoutSession]) -> [(exercise: Exercise, weight: Double)] {
        recentUses(in: history).compactMap { id, uses in
            guard let exercise = ExerciseLibrary.exercise(id: id),
                  let suggestion = suggestion(for: exercise, profile: profile, uses: uses),
                  suggestion.isOutgrown
            else { return nil }
            return (exercise, suggestion.weight)
        }
        .sorted { $0.exercise.name < $1.exercise.name }
    }

    /// Big leg and hip movements need the most weight.
    static func needsHeavy(_ pattern: MovementPattern) -> Bool {
        role(for: pattern) == .heavy
    }

    private enum Role { case heavy, medium, light }

    private static func role(for pattern: MovementPattern) -> Role {
        switch pattern {
        case .squat, .hinge, .carry, .calves: .heavy
        case .push, .pull, .lunge, .conditioning: .medium
        case .shoulders, .biceps, .triceps, .core: .light
        }
    }
}

/// Ways to keep an exercise hard once the heaviest weight owned is too easy, in order.
/// Each step keeps the ones before it except the rep range (a slower, paused rep needs fewer).
enum OverloadStep: Int, Codable, Comparable {
    case none = 0
    /// More reps: 15–20.
    case moreReps = 1
    /// Lower each rep over 3 seconds, 12–15 reps.
    case slowLowering = 2
    /// Slow lowering plus a 2-second pause at the hardest point, 10–12 reps.
    case pause = 3
    /// All of that, with one more set.
    case extraSet = 4

    static func < (a: OverloadStep, b: OverloadStep) -> Bool { a.rawValue < b.rawValue }

    var next: OverloadStep { OverloadStep(rawValue: min(rawValue + 1, OverloadStep.extraSet.rawValue)) ?? .extraSet }

    var reps: ClosedRange<Int>? {
        switch self {
        case .none: nil
        case .moreReps: 15...20
        case .slowLowering: 12...15
        case .pause, .extraSet: 10...12
        }
    }

    var isSlowLowering: Bool { self >= .slowLowering }
    var hasPause: Bool { self >= .pause }
    var addsSet: Bool { self == .extraSet }

    /// Short label for the tag, e.g. "Slow 3-second lowering".
    var title: String {
        switch self {
        case .none: ""
        case .moreReps: "Higher reps"
        case .slowLowering: "Slow 3-second lowering"
        case .pause: "Slow lowering + 2-second pause"
        case .extraSet: "Extra set, slow + pause"
        }
    }

    var symbol: String {
        switch self {
        case .none, .moreReps: "arrow.up.right"
        case .slowLowering: "tortoise.fill"
        case .pause, .extraSet: "pause.circle.fill"
        }
    }

    /// One line on what to do and why, for the Ready screen.
    var explanation: String {
        switch self {
        case .none: ""
        case .moreReps: "You've outgrown this weight, so aim for more reps to keep it challenging."
        case .slowLowering: "You've mastered the higher reps. Now lower each rep slowly, over 3 seconds."
        case .pause: "Lower slowly, then hold for 2 seconds at the hardest point of each rep."
        case .extraSet: "Slow lowering and a pause on every rep, with one more set. The top of the ladder until you get heavier weights."
        }
    }

    /// Added to the spoken cue when a set starts.
    var spokenCue: String {
        switch self {
        case .none: ""
        case .moreReps: " Push for high reps."
        case .slowLowering: " Slow on the way down."
        case .pause: " Slow on the way down, and pause at the hardest point."
        case .extraSet: " Slow down, pause, and there's an extra set today."
        }
    }

    /// Added to the spoken exercise summary.
    var spokenSummary: String {
        switch self {
        case .none, .moreReps: ""
        case .slowLowering: ". Lower each rep slowly, 3 seconds down"
        case .pause, .extraSet: ". Lower each rep slowly, 3 seconds down, then pause 2 seconds at the hardest point"
        }
    }
}
