import SwiftUI

/// FitForge colours (the Watch app can't see the iPhone app's Theme file).
private enum WatchTheme {
    static let blue = Color(red: 0.15, green: 0.45, blue: 0.95)
    static let green = Color(red: 0.12, green: 0.70, blue: 0.52)
}

struct ContentView: View {
    @Environment(WorkoutManager.self) private var workout

    var body: some View {
        Group {
            if workout.isRunning {
                LiveWorkoutView()
            } else {
                IdleView()
            }
        }
        .task { await workout.requestAuthorization() }
        .animation(.snappy, value: workout.isRunning)
    }
}

/// Shown when no workout is running.
private struct IdleView: View {
    var body: some View {
        VStack(spacing: 8) {
            Image(systemName: "figure.strengthtraining.traditional")
                .font(.system(size: 36))
                .foregroundStyle(WatchTheme.green)
            Text("FitForge")
                .font(.headline)
            Text("Start a workout on your iPhone and it'll appear here.")
                .font(.footnote)
                .foregroundStyle(.secondary)
                .multilineTextAlignment(.center)
        }
        .padding()
    }
}

/// During a workout: swipe up/down between controls, heart rate, and more options.
private struct LiveWorkoutView: View {
    var body: some View {
        // In a NavigationStack so a page can put items in the top bar, on the clock's line.
        NavigationStack {
            TabView {
                ControlsPage()
                MetricsPage()
                MoreOptionsPage()
            }
            .tabViewStyle(.verticalPage)
        }
    }
}

// MARK: - Reps for the set just finished

/// During rest: the reps logged for the last set, changed with − / +. (The Digital Crown is left alone, so it
/// still moves between pages.) Shows the new number straight away and sends it to the phone a moment after the
/// last tap.
private struct RepsRow: View {
    @Environment(WorkoutManager.self) private var workout
    let phoneReps: Int
    @State private var pending: Int?
    @State private var sendTask: Task<Void, Never>?

    private var shown: Int { pending ?? phoneReps }

    var body: some View {
        HStack(spacing: 4) {
            step("minus", by: -1).disabled(shown <= 0)
            VStack(spacing: -2) {
                Text("\(shown)")
                    .font(.headline.monospacedDigit())
                    .contentTransition(.numericText())
                Text(shown == 1 ? "rep" : "reps")
                    .font(.system(size: 10))
                    .foregroundStyle(.secondary)
            }
            .frame(minWidth: 26)
            step("plus", by: 1).disabled(shown >= 999)
        }
        .onChange(of: phoneReps) { _, value in
            // The phone caught up (or changed it itself): show its number again.
            if pending == nil || pending == value { pending = nil }
        }
        .accessibilityElement(children: .ignore)
        .accessibilityLabel("Reps for the last set")
        .accessibilityValue("\(shown)")
        .accessibilityAdjustableAction { direction in
            switch direction {
            case .increment: set(shown + 1)
            case .decrement: set(shown - 1)
            @unknown default: break
            }
        }
    }

    private func step(_ symbol: String, by delta: Int) -> some View {
        Button { set(shown + delta) } label: {
            Image(systemName: symbol)
                .font(.system(size: 12, weight: .bold))
                .frame(width: 28, height: 28)
                .background(Circle().fill(Color.gray.opacity(0.3)))
                .contentShape(Circle())
        }
        .buttonStyle(.plain)
    }

    private func set(_ reps: Int) {
        let reps = min(max(0, reps), 999)
        guard reps != shown else { return }
        pending = reps
        sendTask?.cancel()
        sendTask = Task { @MainActor in
            try? await Task.sleep(for: .milliseconds(400))
            guard !Task.isCancelled else { return }
            workout.sendReps(reps)
        }
    }
}

// MARK: - Controls (main page)

private struct ControlsPage: View {
    @Environment(WorkoutManager.self) private var workout
    /// How far the heart rate and set count are lifted in the top bar (negative is up).
    static let topBarLift: CGFloat = -6

    var body: some View {
        if let state = workout.phoneState {
            TimelineView(.periodic(from: .now, by: 1)) { context in
                let timerOver = state.timerEnd.map { $0 <= context.date } ?? false
                let restUp = state.phase == .resting && timerOver && !state.isPaused

                VStack(alignment: .leading, spacing: 4) {
                    Text(restUp ? "Rest's up" : state.title)
                        .font(.headline)
                        .lineLimit(2)
                        .minimumScaleFactor(0.7)

                    // Always room for two lines, so "Up next" shows the whole exercise name
                    // instead of being squeezed to one line by the timer and button.
                    Text(state.detail)
                        .font(.caption2)
                        .foregroundStyle(.secondary)
                        .lineLimit(2)
                        .minimumScaleFactor(0.85)
                        .fixedSize(horizontal: false, vertical: true)

                    Spacer(minLength: 2)

                    if state.phase == .resting, let reps = state.lastReps {
                        // Timer and reps share one row, so the screen isn't squeezed.
                        HStack(alignment: .center, spacing: 4) {
                            timer(state, timerOver: timerOver)
                            Spacer(minLength: 2)
                            RepsRow(phoneReps: reps)
                        }
                    } else {
                        timer(state, timerOver: timerOver)
                    }

                    Spacer(minLength: 2)

                    Button {
                        workout.sendCommand(.primary)
                    } label: {
                        Text(restUp ? "Ready" : state.primaryLabel)
                            .font(.headline)
                            .frame(maxWidth: .infinity)
                    }
                    .buttonStyle(.borderedProminent)
                    .tint(restUp || state.phase == .ready ? WatchTheme.green : WatchTheme.blue)
                }
                .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)   // pinned under the clock; spare room goes above the button
            }
            // Heart rate and sets done sit in the top bar, on the same line as the clock: ♥ 104   0/15   6:36
            .toolbar {
                ToolbarItem(placement: .topBarLeading) {
                    HStack(spacing: 10) {
                        Label(workout.heartRate.map { "\(Int($0))" } ?? "--", systemImage: "heart.fill")
                            .foregroundStyle(WatchTheme.green)
                        Text("\(state.setsDone)/\(state.totalSets)")
                            .foregroundStyle(.secondary)
                    }
                    .font(.caption.weight(.semibold).monospacedDigit())
                    .labelStyle(.titleAndIcon)
                    .fixedSize()
                    // watchOS centres top-bar items in a band taller than the clock; lift them level with the time.
                    .offset(y: Self.topBarLift)
                }
            }
        } else {
            VStack(spacing: 8) {
                ProgressView()
                Text("Syncing with your iPhone…")
                    .font(.footnote)
                    .foregroundStyle(.secondary)
            }
        }
    }

    @ViewBuilder
    private func timer(_ state: WatchWorkoutState, timerOver: Bool) -> some View {
        if state.isPaused {
            Text(state.pausedRemaining.map(format) ?? "Paused")
                .font(.system(size: 34, weight: .bold, design: .rounded).monospacedDigit())
                .foregroundStyle(.secondary)
        } else if let start = state.timerStart, let end = state.timerEnd, start < end, !timerOver {
            // A little smaller while the reps row is showing, so everything still fits on small watches.
            Text(timerInterval: start...end, countsDown: true)
                .font(.system(size: state.lastReps == nil ? 34 : 30, weight: .bold, design: .rounded).monospacedDigit())
                .foregroundStyle(state.phase == .resting ? WatchTheme.blue : .primary)
        } else if state.phase == .working {
            Text("GO")
                .font(.system(size: 34, weight: .black, design: .rounded))
                .foregroundStyle(WatchTheme.green)
        }
    }

    private func format(_ seconds: TimeInterval) -> String {
        let total = Int(seconds.rounded(.up))
        return String(format: "%d:%02d", total / 60, total % 60)
    }
}

// MARK: - Heart rate and calories

private struct MetricsPage: View {
    @Environment(WorkoutManager.self) private var workout

    var body: some View {
        VStack(alignment: .leading, spacing: 6) {
            if let start = workout.startDate {
                Text(start, style: .timer)
                    .font(.system(.title2, design: .rounded, weight: .semibold).monospacedDigit())
                    .foregroundStyle(WatchTheme.blue)
            }

            HStack(alignment: .firstTextBaseline, spacing: 4) {
                Text(workout.heartRate.map { "\(Int($0))" } ?? "--")
                    .font(.system(size: 44, weight: .bold, design: .rounded).monospacedDigit())
                Image(systemName: "heart.fill")
                    .foregroundStyle(WatchTheme.green)
                    .symbolEffect(.pulse, isActive: workout.heartRate != nil)
                Text("BPM")
                    .font(.footnote.weight(.semibold))
                    .foregroundStyle(.secondary)
            }

            HStack(alignment: .firstTextBaseline, spacing: 4) {
                Text("\(Int(workout.activeCalories))")
                    .font(.system(.title3, design: .rounded, weight: .semibold).monospacedDigit())
                Text("CAL")
                    .font(.footnote.weight(.semibold))
                    .foregroundStyle(.secondary)
            }
            .foregroundStyle(WatchTheme.green)

            Spacer(minLength: 0)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
    }
}

// MARK: - Skips, pause and rest time

private struct MoreOptionsPage: View {
    @Environment(WorkoutManager.self) private var workout

    // No ScrollView: a page that scrolls turns its page dot into a long scroll bar. Everything fits on one
    // screen instead, dropping the "end from your iPhone" note on small watches when three buttons are showing.
    var body: some View {
        ViewThatFits(in: .vertical) {
            options(withNote: true)
            options(withNote: false)
        }
        .frame(maxHeight: .infinity)
    }

    private func options(withNote: Bool) -> some View {
        let state = workout.phoneState
        return VStack(spacing: 8) {
            if state?.phase == .resting {
                HStack(spacing: 8) {
                    Button("−15s") { workout.sendCommand(.removeRest) }
                    Button("+15s") { workout.sendCommand(.addRest) }
                }
            }

            if state?.phase == .ready || state?.phase == .working {
                Button {
                    workout.sendCommand(.skipSet)
                } label: {
                    Label("Skip set", systemImage: "forward")
                        .frame(maxWidth: .infinity)
                }
                Button {
                    workout.sendCommand(.skipExercise)
                } label: {
                    Label("Skip exercise", systemImage: "forward.end")
                        .frame(maxWidth: .infinity)
                }
            }

            Button {
                workout.sendCommand(.togglePause)
            } label: {
                Label(state?.isPaused == true ? "Resume" : "Pause",
                      systemImage: state?.isPaused == true ? "play.fill" : "pause.fill")
                    .frame(maxWidth: .infinity)
            }
            .tint(WatchTheme.blue)

            if withNote {
                Text("End the workout from your iPhone.")
                    .font(.caption2)
                    .foregroundStyle(.secondary)
                    .multilineTextAlignment(.center)
                    .padding(.top, 4)
            }
        }
        .padding(.trailing, 10)   // clear of the page dots
    }
}

#Preview {
    ContentView()
        .environment(WorkoutManager.shared)
}
