import SwiftUI
import RealityKit

/// Test screen for 3D Chip. Not part of workouts: it's here to see how a 3D Chip looks and moves on a phone
/// before deciding anything. Each mode plays an animation stored in its own file in Resources:
/// - Idle: `Chip3DIdle.usdz`, Mixamo's standing idle on the 30k-triangle Chip.
/// - Curl: `Chip3DCurl.usdz`, Mixamo's motion-capture alternating dumbbell curl, with a dumbbell bound to each hand bone
///   (so they can't slip).
/// - Conc.: `Chip3DConcCurl.usdz`, a seated concentration curl: the working arm's motion comes from Mixamo's curl,
///   turned so the elbow stays braced on his inner thigh; bench and dumbbell included.
/// - Push-up: `Chip3DPushUp.usdz`, Mixamo's motion-capture push-up, hands planted flat.
struct Chip3DLabView: View {
    @State private var lab = Chip3DLab()

    var body: some View {
        VStack(spacing: 0) {
            RealityView { content in
                content.camera = .virtual
                await lab.load(into: &content)
            }
            .realityViewCameraControls(.orbit)
            .overlay {
                if let message = lab.message {
                    Text(message)
                        .font(.callout)
                        .multilineTextAlignment(.center)
                        .padding()
                        .background(.regularMaterial, in: RoundedRectangle(cornerRadius: 12))
                        .padding()
                }
            }

            VStack(spacing: 12) {
                Picker("Move", selection: $lab.mode) {
                    ForEach(Chip3DLab.Mode.allCases) { mode in
                        Text(mode.title).tag(mode)
                    }
                }
                .pickerStyle(.segmented)

                HStack {
                    Text(lab.mode.note)
                        .font(.footnote)
                        .foregroundStyle(.secondary)
                    Spacer()
                    Button(lab.paused ? "Play" : "Pause", systemImage: lab.paused ? "play.fill" : "pause.fill") {
                        lab.paused.toggle()
                    }
                    .labelStyle(.iconOnly)
                    .buttonStyle(.bordered)
                }
                Text("Drag to spin around Chip, pinch to zoom.")
                    .font(.footnote)
                    .foregroundStyle(.secondary)
                    .frame(maxWidth: .infinity, alignment: .leading)
            }
            .padding()
            .background(.bar)
        }
        .navigationTitle("Chip 3D (test)")
        .navigationBarTitleDisplayMode(.inline)
    }
}

@Observable
@MainActor
final class Chip3DLab {
    enum Mode: String, CaseIterable, Identifiable {
        case idle, curl, concentrationCurl, pushUp
        var id: Self { self }
        var title: String {
            switch self {
            case .idle: "Idle"
            case .curl: "Curl"
            case .concentrationCurl: "Conc."
            case .pushUp: "Push-up"
            }
        }
        var note: String {
            switch self {
            case .idle: "Mixamo standing idle."
            case .curl: "Mixamo alternating dumbbell curl."
            case .concentrationCurl: "Seated concentration curl."
            case .pushUp: "Mixamo motion-capture push-up."
            }
        }
        var file: String {
            switch self {
            case .idle: "Chip3DIdle"
            case .curl: "Chip3DCurl"
            case .concentrationCurl: "Chip3DConcCurl"
            case .pushUp: "Chip3DPushUp"
            }
        }
    }

    var mode: Mode = .idle { didSet { if mode != oldValue { modeChanged() } } }
    var paused = false { didSet { if paused { playback?.pause() } else { playback?.resume() } } }
    var message: String? = "Loading Chip…"

    @ObservationIgnored private let stage = Entity()
    @ObservationIgnored private var chips: [Mode: Entity] = [:]
    @ObservationIgnored private var playback: AnimationPlaybackController?

    func load(into content: inout RealityViewCameraContent) async {
        content.add(stage)
        addSceneDressing()
        for mode in Mode.allCases {
            if let chip = try? await Entity(named: mode.file) {
                chip.isEnabled = false
                stage.addChild(chip)
                chips[mode] = chip
            }
        }
        modeChanged()
    }

    private func addSceneDressing() {
        let floor = ModelEntity(mesh: .generatePlane(width: 4, depth: 4, cornerRadius: 0.4),
                                materials: [SimpleMaterial(color: UIColor(red: 0.76, green: 0.89, blue: 0.85, alpha: 1), roughness: 0.9, isMetallic: false)])
        stage.addChild(floor)

        let sun = DirectionalLight()
        sun.light.intensity = 2800
        sun.shadow = DirectionalLightComponent.Shadow(maximumDistance: 4, depthBias: 2)
        sun.look(at: [0, 0.8, 0], from: [1.5, 3, 2], relativeTo: nil)
        stage.addChild(sun)

        let fill = DirectionalLight()
        fill.light.intensity = 900
        fill.look(at: [0, 0.8, 0], from: [-2, 1.5, -1], relativeTo: nil)
        stage.addChild(fill)

        let camera = PerspectiveCamera()
        camera.look(at: [0, 0.8, 0], from: [1.9, 1.3, 2.6], relativeTo: nil)
        stage.addChild(camera)
    }

    private func modeChanged() {
        playback?.stop()
        playback = nil
        for (mode, chip) in chips { chip.isEnabled = mode == self.mode }
        guard let chip = chips[mode] else {
            message = "Couldn't load \(mode.file).usdz."
            return
        }
        message = nil
        if let animated = Self.firstAnimated(chip), let animation = animated.availableAnimations.first {
            playback = animated.playAnimation(animation.repeat())
            if paused { playback?.pause() }
        }
    }

    private static func firstAnimated(_ entity: Entity) -> Entity? {
        if !entity.availableAnimations.isEmpty { return entity }
        for child in entity.children {
            if let found = firstAnimated(child) { return found }
        }
        return nil
    }
}

#Preview {
    NavigationStack { Chip3DLabView() }
}
