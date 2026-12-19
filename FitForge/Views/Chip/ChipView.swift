import SwiftUI

/// Chip doing an exercise on a loop: one rep every 4 seconds, with the worked muscle glowing
/// amber as the effort peaks. Tap to pause. With Reduce Motion on, he holds the peak pose.
struct ChipView: View {
    let demo: ChipDemo

    /// Seconds for one rep (start → peak → start).
    static let repSeconds = 4.0

    @Environment(\.colorScheme) private var colorScheme
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @State private var start = Date.now
    /// Where the rep was when paused (nil while playing).
    @State private var pausedAt: TimeInterval?

    var body: some View {
        TimelineView(.animation(minimumInterval: nil, paused: reduceMotion || pausedAt != nil)) { timeline in
            let elapsed = pausedAt ?? timeline.date.timeIntervalSince(start)
            ChipCanvas(demo: demo, p: reduceMotion ? 1 : Self.effort(at: elapsed), dark: colorScheme == .dark)
        }
        .aspectRatio(ChipDrawing.size.width / ChipDrawing.size.height, contentMode: .fit)
        .clipShape(RoundedRectangle(cornerRadius: 20, style: .continuous))
        .overlay(alignment: .bottomTrailing) {
            if pausedAt != nil, !reduceMotion {
                Image(systemName: "play.fill")
                    .font(.subheadline.weight(.bold))
                    .foregroundStyle(.white)
                    .frame(width: 36, height: 36)
                    .background(.black.opacity(0.35), in: Circle())
                    .padding(12)
                    .transition(.opacity)
            }
        }
        .contentShape(Rectangle())
        .onTapGesture { togglePause() }
        .animation(.snappy, value: pausedAt == nil)
        .accessibilityElement()
        .accessibilityLabel(demo.accessibilityLabel)
        .accessibilityAddTraits(.isImage)
        .accessibilityHint(reduceMotion ? "" : (pausedAt == nil ? "Double-tap to pause." : "Double-tap to play."))
    }

    /// 0 at the start of a rep, 1 at peak effort, easing smoothly between.
    static func effort(at seconds: TimeInterval) -> Double {
        (1 - cos(seconds / repSeconds * 2 * .pi)) / 2
    }

    private func togglePause() {
        guard !reduceMotion else { return }
        if let pausedAt {
            start = Date.now.addingTimeInterval(-pausedAt)
            self.pausedAt = nil
        } else {
            pausedAt = Date.now.timeIntervalSince(start)
        }
    }
}

/// Chip frozen at one point in the rep (0 = start, 1 = peak effort).
struct ChipCanvas: View {
    let demo: ChipDemo
    let p: Double
    var dark = false

    var body: some View {
        Canvas { context, size in
            ChipDrawing.draw(demo, p: p, dark: dark, in: context, size: size)
        }
        .aspectRatio(ChipDrawing.size.width / ChipDrawing.size.height, contentMode: .fit)
    }
}

// MARK: - Previews

/// Scrub through a rep by hand, to check the poses.
private struct ChipScrubber: View {
    let demo: ChipDemo
    @State private var p = 0.0

    var body: some View {
        VStack(spacing: 12) {
            ChipCanvas(demo: demo, p: p)
                .clipShape(RoundedRectangle(cornerRadius: 20, style: .continuous))
            Slider(value: $p, in: 0...1)
            Text("p = \(p, format: .number.precision(.fractionLength(2)))")
                .font(.caption.monospacedDigit())
        }
        .padding()
    }
}

#Preview("Curl") {
    ChipView(demo: .curl).padding()
}

#Preview("Hammer curl") {
    ChipView(demo: .hammerCurl).padding()
}

#Preview("Dumbbell squat") {
    ChipView(demo: .dumbbellSquat).padding()
}

#Preview("Arnold press") {
    ChipView(demo: .arnoldPress).padding()
}

#Preview("Decline push-up") {
    ChipView(demo: .declinePushUp).padding()
}

#Preview("Concentration curl") {
    ChipView(demo: .concentrationCurl).padding()
}

#Preview("Single-leg glute bridge") {
    ChipView(demo: .singleLegGluteBridge).padding()
}

#Preview("Goblet squat") {
    ChipView(demo: .gobletSquat).padding()
}

#Preview("Squat, dark") {
    ChipView(demo: .dumbbellSquat).padding().preferredColorScheme(.dark)
}

#Preview("Scrub the squat") {
    ChipScrubber(demo: .dumbbellSquat)
}
