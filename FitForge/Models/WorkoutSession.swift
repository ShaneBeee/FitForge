import Foundation
import SwiftData

enum SessionStatus: String, Codable {
    case inProgress
    case completed
    case endedEarly
}

/// One workout, from start to finish. Saved as it happens, so nothing is lost if the app closes.
@Model
final class WorkoutSession {
    var startDate: Date = Date.now
    var endDate: Date? = nil
    var dayRaw: String = "A"
    var statusRaw: String = SessionStatus.inProgress.rawValue
    var savedToHealth: Bool = false

    /// Estimated active calories, and how they were estimated (CalorieMethod raw value).
    var activeCalories: Double? = nil
    var calorieMethodRaw: String = ""
    var averageHeartRate: Double? = nil
    /// How hard it felt, 1–10 (Apple's workout effort scale).
    var effort: Int? = nil
    /// The effort is rated but not yet attached to the workout in Apple Health. Happens when the
    /// Watch saved the workout and it hasn't synced to the iPhone yet; retried when the app opens.
    var effortPendingHealth: Bool = false

    @Relationship(deleteRule: .cascade, inverse: \SetLog.session)
    var sets: [SetLog]? = []

    init(day: WorkoutDay, startDate: Date = .now) {
        self.dayRaw = day.id
        self.startDate = startDate
    }

    var day: WorkoutDay {
        get { WorkoutPlans.day(id: dayRaw) }
        set { dayRaw = newValue.id }
    }

    var status: SessionStatus {
        get { SessionStatus(rawValue: statusRaw) ?? .inProgress }
        set { statusRaw = newValue.rawValue }
    }

    var calorieMethod: CalorieMethod? {
        CalorieMethod(rawValue: calorieMethodRaw)
    }
}

/// One set within a workout — done or skipped.
@Model
final class SetLog {
    var exerciseID: String = ""
    var exerciseName: String = ""
    var exerciseIndex: Int = 0
    var setNumber: Int = 1

    var targetRepsLow: Int? = nil
    var targetRepsHigh: Int? = nil
    var targetSeconds: Int? = nil

    var actualReps: Int? = nil
    var actualSeconds: Int? = nil
    var wasSkipped: Bool = false
    var completedAt: Date = Date.now
    /// Weight used (lb per dumbbell, or the kettlebell), when the exercise uses one.
    var weightLbs: Double? = nil
    /// Overload ladder step it was done at (OverloadStep raw value; 0 = plain sets).
    var overloadStepRaw: Int = 0

    var session: WorkoutSession?

    init(planned: PlannedExercise, exerciseIndex: Int, setNumber: Int) {
        self.exerciseID = planned.exercise.id
        self.exerciseName = planned.exercise.name
        self.exerciseIndex = exerciseIndex
        self.setNumber = setNumber
        self.targetRepsLow = planned.reps?.lowerBound
        self.targetRepsHigh = planned.reps?.upperBound
        self.targetSeconds = planned.seconds
        self.weightLbs = planned.weightLbs
        self.overloadStepRaw = planned.overload.rawValue
    }

    /// A bare set, filled in afterwards (used when restoring a backup).
    init(exerciseID: String, exerciseName: String, exerciseIndex: Int, setNumber: Int) {
        self.exerciseID = exerciseID
        self.exerciseName = exerciseName
        self.exerciseIndex = exerciseIndex
        self.setNumber = setNumber
    }

    /// True if this set reached the top of its target (all the reps, or the full time).
    var hitTarget: Bool {
        guard !wasSkipped else { return false }
        if let targetRepsHigh, let actualReps { return actualReps >= targetRepsHigh }
        if let targetSeconds, let actualSeconds { return actualSeconds >= targetSeconds }
        return false
    }

    /// e.g. "12 reps", "30 sec" or "Skipped"
    var resultText: String {
        if wasSkipped { return "Skipped" }
        let weight = weightLbs.map { " @ \(EquipmentItem.format($0)) lb" } ?? ""
        if let actualReps { return "\(actualReps) reps\(weight)" }
        if let actualSeconds { return "\(actualSeconds) sec\(weight)" }
        return "Done"
    }
}
