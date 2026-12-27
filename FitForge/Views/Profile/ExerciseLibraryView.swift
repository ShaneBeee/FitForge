import SwiftUI

/// Every exercise in FitForge, grouped by movement. Tap one for how to do it, with Chip
/// showing the movement where he knows it. Handy for looking things up, and for testing; the Chip
/// filter lists only the exercises he demos.
struct ExerciseLibraryView: View {
    let profile: UserProfile

    @State private var search = ""
    @State private var show: Filter = .all

    private enum Filter: Hashable { case all, canDoNow, withChip }

    private static let chipCount = ExerciseLibrary.all.filter { Chip3DDemo.forExercise($0.id) != nil }.count
    @State private var detail: PlannedExercise?

    private struct LibrarySection: Identifiable {
        let pattern: MovementPattern
        let exercises: [Exercise]
        var id: String { pattern.rawValue }
    }

    private var sections: [LibrarySection] {
        let query = search.trimmingCharacters(in: .whitespaces)
        return MovementPattern.allCases.compactMap { pattern in
            let exercises = ExerciseLibrary.all
                .filter { exercise in
                    exercise.pattern == pattern
                        && (show != .canDoNow || WorkoutBuilder.isAvailable(exercise, for: profile))
                        && (show != .withChip || Chip3DDemo.forExercise(exercise.id) != nil)
                        && (query.isEmpty
                            || exercise.name.localizedCaseInsensitiveContains(query)
                            || exercise.summary.localizedCaseInsensitiveContains(query))
                }
                .sorted { lhs, rhs in
                    lhs.difficulty != rhs.difficulty ? lhs.difficulty < rhs.difficulty : lhs.name < rhs.name
                }
            return exercises.isEmpty ? nil : LibrarySection(pattern: pattern, exercises: exercises)
        }
    }

    var body: some View {
        List {
            Section {
                Picker("Show", selection: $show) {
                    Text("All \(ExerciseLibrary.all.count)").tag(Filter.all)
                    Text("Can do now").tag(Filter.canDoNow)
                    Text("Chip \(Self.chipCount)").tag(Filter.withChip)
                }
                .pickerStyle(.segmented)
            } footer: {
                Label("Exercises with this badge have Chip showing how it's done.", systemImage: "figure.strengthtraining.traditional")
            }

            ForEach(sections) { section in
                Section(section.pattern.title) {
                    ForEach(section.exercises) { exercise in
                        Button {
                            detail = WorkoutBuilder.prescribe(exercise, for: profile)
                        } label: {
                            row(exercise)
                        }
                        .buttonStyle(.plain)
                    }
                }
            }
        }
        .navigationTitle("Exercise library")
        .searchable(text: $search, prompt: "Search exercises")
        .overlay {
            if sections.isEmpty {
                if search.isEmpty {
                    ContentUnavailableView("Nothing to show", systemImage: "dumbbell",
                                           description: Text("No exercises fit your current equipment and settings."))
                } else {
                    ContentUnavailableView.search(text: search)
                }
            }
        }
        .sheet(item: $detail) { planned in
            ExerciseDetailView(planned: planned)
        }
    }

    private func row(_ exercise: Exercise) -> some View {
        let available = WorkoutBuilder.isAvailable(exercise, for: profile)
        return HStack(spacing: 12) {
            Image(systemName: exercise.pattern.systemImage)
                .font(.title3)
                .foregroundStyle(available ? Theme.blue : .secondary)
                .frame(width: 30)
            VStack(alignment: .leading, spacing: 2) {
                HStack(spacing: 6) {
                    Text(exercise.name)
                        .font(.body.weight(.semibold))
                        .foregroundStyle(available ? .primary : .secondary)
                    if Chip3DDemo.forExercise(exercise.id) != nil {
                        Image(systemName: "figure.strengthtraining.traditional")
                            .font(.caption)
                            .foregroundStyle(Theme.teal)
                            .accessibilityLabel("Animated demo")
                    }
                }
                Text(subtitle(exercise, available: available))
                    .font(.caption)
                    .foregroundStyle(.secondary)
            }
            Spacer(minLength: 0)
            Image(systemName: "chevron.right")
                .font(.caption.weight(.semibold))
                .foregroundStyle(.tertiary)
        }
        .contentShape(Rectangle())
    }

    /// e.g. "Beginner · Dumbbells" or "Intermediate · Pull-up bar · Not in your workouts"
    private func subtitle(_ exercise: Exercise, available: Bool) -> String {
        let equipment = EquipmentKind.allCases.filter { exercise.equipment.contains($0) }.map(\.title)
        var parts = [exercise.difficulty.title, equipment.isEmpty ? "Bodyweight" : equipment.joined(separator: ", ")]
        if !available { parts.append("Not in your workouts") }
        return parts.joined(separator: " · ")
    }
}
