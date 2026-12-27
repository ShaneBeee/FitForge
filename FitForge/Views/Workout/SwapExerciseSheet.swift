import SwiftUI
import SwiftData

/// Swap an exercise in a workout for another that works the same muscles and fits the user's
/// equipment and joints: just the next time this workout is done, or every time.
struct SwapExerciseSheet: View {
    let planned: PlannedExercise
    let workout: PlannedWorkout
    let profile: UserProfile

    @Environment(\.modelContext) private var context
    @Environment(\.dismiss) private var dismiss
    @State private var always = false

    /// The exercise the plan picked (the one a swap replaces).
    private var originalID: String { planned.swappedFromID ?? planned.exercise.id }
    private var options: [Exercise] { WorkoutBuilder.swapOptions(for: planned, in: workout, profile: profile) }
    private var sameMovement: [Exercise] { options.filter { $0.pattern == planned.exercise.pattern } }
    private var similar: [Exercise] { options.filter { $0.pattern != planned.exercise.pattern } }

    var body: some View {
        NavigationStack {
            List {
                Section {
                    Picker("How long", selection: $always) {
                        Text("Just next time").tag(false)
                        Text("Every time").tag(true)
                    }
                    .pickerStyle(.segmented)
                } footer: {
                    Text(always
                         ? "\(planned.exercise.name) is replaced in every workout until you change it back (Profile › Swapped exercises)."
                         : "Only the next \(workout.day.title). After that, the plan goes back to normal.")
                }

                if let original = planned.swappedFromID.flatMap({ ExerciseLibrary.exercise(id: $0) }) {
                    Section {
                        Button {
                            profile.clearSwap(for: original.id, dayID: workout.day.id, alsoAlways: true)
                            save()
                        } label: {
                            Label("Back to \(original.name)", systemImage: "arrow.uturn.backward")
                        }
                    } footer: {
                        Text("This workout normally has \(original.name).")
                    }
                }

                if !sameMovement.isEmpty {
                    Section("Same movement") {
                        ForEach(sameMovement) { row($0) }
                    }
                }
                if !similar.isEmpty {
                    Section("Works the same main muscle") {
                        ForEach(similar) { row($0) }
                    }
                }
                if options.isEmpty {
                    Section {
                        Text("Nothing else fits your equipment and settings for this one.")
                            .foregroundStyle(.secondary)
                    }
                }
            }
            .navigationTitle("Swap \(planned.exercise.name)")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button("Cancel") { dismiss() }
                }
            }
        }
    }

    private func row(_ exercise: Exercise) -> some View {
        Button {
            profile.setSwap(from: originalID, to: exercise.id, dayID: workout.day.id, always: always)
            save()
        } label: {
            VStack(alignment: .leading, spacing: 3) {
                Text(exercise.name)
                    .font(.headline)
                    .foregroundStyle(.primary)
                Text("\(exercise.difficulty.title) · \(exercise.muscles.map(\.title).joined(separator: ", "))")
                    .font(.caption)
                    .foregroundStyle(.secondary)
            }
        }
    }

    private func save() {
        try? context.save()
        dismiss()
    }
}

/// Profile list of exercises that are always swapped, with a way to undo each.
struct SwappedExercisesView: View {
    let profile: UserProfile
    @Environment(\.modelContext) private var context

    var body: some View {
        List {
            if profile.alwaysSwaps.isEmpty {
                Text("No swaps. In a workout, long-press an exercise (or open it) and choose Swap.")
                    .foregroundStyle(.secondary)
            }
            ForEach(profile.alwaysSwaps, id: \.from) { swap in
                HStack {
                    VStack(alignment: .leading, spacing: 3) {
                        Text(ExerciseLibrary.exercise(id: swap.to)?.name ?? swap.to)
                            .font(.headline)
                        Text("instead of \(ExerciseLibrary.exercise(id: swap.from)?.name ?? swap.from)")
                            .font(.caption)
                            .foregroundStyle(.secondary)
                    }
                    Spacer()
                    Button("Undo") {
                        profile.exerciseSwapsRaw.removeAll { $0 == "\(swap.from)>\(swap.to)" }
                        try? context.save()
                    }
                    .buttonStyle(.bordered)
                }
            }
        }
        .navigationTitle("Swapped exercises")
    }
}
