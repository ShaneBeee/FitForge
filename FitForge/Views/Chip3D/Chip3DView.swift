import SwiftUI
import RealityKit

/// The exercises 3D Chip can demonstrate, each an animation file in Resources
/// (made with Meshy and Mixamo; see Tools/chip3d).
enum Chip3DDemo: String, CaseIterable, Identifiable {
    case curl, concentrationCurl, pushUp, bodyweightSquat, gobletSquat, deadHang, row, reverseLunge, dbReverseLunge, splitSquat, floorPress, benchPress, overheadPress, oneArmRow, chestSupportedRow, bulgarian, dbBulgarian, inclinePress, declinePress, seatedPress

    var id: String { rawValue }

    /// The USDZ file in Resources (without the extension).
    var file: String {
        switch self {
        case .curl: "Chip3DCurl"
        case .concentrationCurl: "Chip3DConcCurl"
        case .pushUp: "Chip3DPushUp"
        case .bodyweightSquat: "Chip3DSquat"
        case .gobletSquat: "Chip3DGobletSquat"
        case .deadHang: "Chip3DDeadHang"
        case .row: "Chip3DRow"
        case .reverseLunge: "Chip3DReverseLunge"
        case .dbReverseLunge: "Chip3DDBReverseLunge"
        case .splitSquat: "Chip3DSplitSquat"
        case .floorPress: "Chip3DFloorPress"
        case .benchPress: "Chip3DBenchPress"
        case .overheadPress: "Chip3DOverheadPress"
        case .oneArmRow: "Chip3DOneArmRow"
        case .chestSupportedRow: "Chip3DChestSupportedRow"
        case .bulgarian: "Chip3DBulgarian"
        case .dbBulgarian: "Chip3DDBBulgarian"
        case .inclinePress: "Chip3DInclinePress"
        case .declinePress: "Chip3DDeclinePress"
        case .seatedPress: "Chip3DSeatedPress"
        }
    }

    /// The demo for an exercise, if Chip has one.
    static func forExercise(_ id: String) -> Chip3DDemo? {
        switch id {
        case "db-curl": .curl
        case "concentration-curl": .concentrationCurl
        case "push-up": .pushUp
        case "bodyweight-squat": .bodyweightSquat
        case "goblet-squat": .gobletSquat
        case "dead-hang": .deadHang
        case "bent-over-row": .row
        case "reverse-lunge": .reverseLunge
        case "db-reverse-lunge": .dbReverseLunge
        case "split-squat": .splitSquat
        case "db-floor-press": .floorPress
        case "db-bench-press": .benchPress
        case "db-overhead-press": .overheadPress
        case "supported-one-arm-row", "paused-one-arm-row": .oneArmRow
        case "chest-supported-row": .chestSupportedRow
        case "bulgarian-split-squat": .bulgarian
        case "db-bulgarian-split-squat": .dbBulgarian
        case "db-incline-press": .inclinePress
        case "db-decline-press": .declinePress
        case "seated-db-press": .seatedPress
        default: nil
        }
    }

    /// Where the camera sits and what it looks at (metres; Chip faces +z, his left is +x). Most are
    /// fitted by Tools/chip3d/fit.py so every frame of the move, props included, fits the card with a margin.
    var camera: (from: SIMD3<Float>, at: SIMD3<Float>) {
        switch self {
        case .curl: ([1.1, 1.25, 2.6], [0, 1.0, 0])
        case .concentrationCurl: ([1.3, 1.0, 2.1], [0, 0.55, 0.1])
        case .pushUp: ([2.2, 0.85, 1.4], [0, 0.3, 0.05])
        case .bodyweightSquat: ([1.51, 1.34, 2.63], [-0.11, 0.88, 0.14])
        case .gobletSquat: ([1.63, 1.34, 2.56], [0.01, 0.88, 0.08])
        case .deadHang: ([1.44, 1.48, 3.38], [0.03, 1.2, 0])
        case .row: ([1.77, 1.09, 1.93], [0.01, 0.72, 0.26])
        case .reverseLunge: ([2.38, 1.33, 1.76], [-0.01, 0.84, -0.14])
        case .dbReverseLunge: ([2.37, 1.33, 1.78], [-0.04, 0.84, -0.13])
        case .splitSquat: ([2.1, 1.25, 1.53], [0.02, 0.87, -0.12])
        case .floorPress: ([1.64, 1.0, 0.58], [-0.05, 0.33, -0.13])
        case .benchPress: ([2.3, 1.33, 1.0], [-0.02, 0.54, -0.11])
        case .overheadPress: ([1.44, 1.25, 3.15], [0, 0.99, 0.06])
        case .oneArmRow: ([-2.29, 1.29, 1.14], [-0.01, 0.7, 0.4])   // his right side, where the dumbbell works
        case .chestSupportedRow: ([2.42, 1.26, 0.62], [-0.02, 0.62, -0.02])
        case .bulgarian: ([2.33, 1.38, 1.1], [0.17, 0.86, -0.49])
        case .dbBulgarian: ([2.33, 1.38, 1.1], [0.17, 0.86, -0.5])
        case .inclinePress: ([2.67, 1.34, 1.19], [0.03, 0.71, -0.08])
        case .declinePress: ([2.06, 1.34, 0.93], [-0.05, 0.61, 0.01])
        case .seatedPress: ([1.37, 1.19, 2.78], [0.03, 0.81, 0.1])
        }
    }

    var accessibilityLabel: String {
        switch self {
        case .curl: "Chip doing alternating dumbbell curls"
        case .concentrationCurl: "Chip doing a seated concentration curl"
        case .pushUp: "Chip doing push-ups"
        case .bodyweightSquat: "Chip doing bodyweight squats"
        case .gobletSquat: "Chip doing goblet squats, holding a dumbbell upright at his chest"
        case .deadHang: "Chip hanging from a pull-up bar"
        case .row: "Chip doing bent-over dumbbell rows"
        case .reverseLunge: "Chip doing reverse lunges"
        case .dbReverseLunge: "Chip doing reverse lunges holding dumbbells at his sides"
        case .splitSquat: "Chip doing split squats"
        case .floorPress: "Chip lying on the floor pressing two dumbbells up"
        case .benchPress: "Chip on a flat bench pressing two dumbbells up"
        case .overheadPress: "Chip pressing two dumbbells overhead"
        case .oneArmRow: "Chip rowing one dumbbell with his other hand braced on a bench"
        case .chestSupportedRow: "Chip lying chest-down on an incline bench rowing two dumbbells"
        case .bulgarian: "Chip doing Bulgarian split squats with his back foot on a bench"
        case .dbBulgarian: "Chip doing Bulgarian split squats holding dumbbells, back foot on a bench"
        case .inclinePress: "Chip on an incline bench pressing two dumbbells up"
        case .declinePress: "Chip on a decline bench pressing two dumbbells up"
        case .seatedPress: "Chip seated against a backrest pressing two dumbbells overhead"
        }
    }
}

/// Loaded 3D Chips, kept so opening the same exercise again (or the next set) is instant.
/// Loads each demo once and hands out copies.
///
/// Shared Chip: Chip's body and the props' textures live once in the app, in `Chip3DBody.usdz` and
/// `Chip3DProps.usdz`. Each demo is a small `Chip3D<Name>Anim.usdz` holding the animation, skeleton and prop
/// shapes, with a one-triangle stand-in body. RealityKit loads each file as one skinned model, so the real body
/// (Chip3DBody) is added beside the demo and, every frame, takes the demo model's joint pose (same skeleton, same
/// joint order); the props get their textured materials back by mesh name.
/// If anything is missing it falls back to the demo's old all-in-one file, if that is still in the app.
@MainActor
enum Chip3DCache {
    /// Set to false to go back to the all-in-one files (while they are still in the app).
    static let useShared = true

    private static var loaded: [Chip3DDemo: Entity] = [:]
    private static var sharedTried = false
    private static var bodyFile: Entity?
    private static var propMaterials: [String: any RealityKit.Material] = [:]

    /// A fresh copy of the demo's scene, ready to add to a view.
    static func entity(for demo: Chip3DDemo) async throws -> Entity {
        if let template = loaded[demo] { return template.clone(recursive: true) }
        let template: Entity
        if useShared, let shared = try? await sharedScene(for: demo) {
            template = shared
        } else {
            template = try await Entity(named: demo.file)
        }
        loaded[demo] = template
        return template.clone(recursive: true)
    }

    private struct Missing: Error {}

    private static func sharedScene(for demo: Chip3DDemo) async throws -> Entity {
        await loadShared()
        guard let bodyFile else { throw Missing() }
        let scene = try await Entity(named: demo.file + "Anim")
        // The stand-in body (one tiny triangle) keeps playing the animation; each frame its joint pose is copied
        // onto the real body beside it (see Chip3DModel.load).
        paintProps(in: scene)
        let animPart = Entity(); animPart.name = animPartName; animPart.addChild(scene)
        let bodyPart = Entity(); bodyPart.name = bodyPartName; bodyPart.addChild(bodyFile.clone(recursive: true))
        let root = Entity(); root.addChild(animPart); root.addChild(bodyPart)
        return root
    }

    static let animPartName = "Chip3DAnimPart"
    static let bodyPartName = "Chip3DBodyPart"

    private static func loadShared() async {
        guard !sharedTried else { return }
        sharedTried = true
        bodyFile = try? await Entity(named: "Chip3DBody")
        // RealityKit loads a skinned file as one model; each USD mesh (Dumbbell, Bench...) is a model inside its
        // MeshResource, pointing at one of the component's materials.
        if let file = try? await Entity(named: "Chip3DProps") {
            for entity in models(in: file) {
                guard let component = entity.components[ModelComponent.self] else { continue }
                for part in component.mesh.contents.models {
                    guard let key = propKey(part.id), propMaterials[key] == nil,
                          let index = part.parts.first?.materialIndex, index < component.materials.count else { continue }
                    propMaterials[key] = component.materials[index]
                }
            }
        }
    }

    /// The entity's name with its ancestors' names, so a mesh nested under "LeftDumbbell" still says Dumbbell.
    private static func path(of entity: Entity) -> String {
        var names: [String] = []; var e: Entity? = entity
        while let current = e { names.append(current.name); e = current.parent }
        return names.reversed().joined(separator: "/")
    }

    /// Gives each prop mesh (LeftDumbbell, Dumbbell0, Bench, InclineBench...) its shared textured material.
    private static func paintProps(in root: Entity) {
        for entity in models(in: root) {
            guard var component = entity.components[ModelComponent.self] else { continue }
            for part in component.mesh.contents.models {
                guard let key = propKey(part.id), let material = propMaterials[key] else { continue }
                for piece in part.parts where piece.materialIndex < component.materials.count {
                    component.materials[piece.materialIndex] = material
                }
            }
            entity.components.set(component)
        }
    }

    /// Which shared prop a mesh is, from its name (LeftDumbbell, Dumbbell0, Bench, InclineBench...).
    private static func propKey(_ name: String) -> String? {
        if name.contains("InclineBench") { return "InclineBench" }
        if name.contains("Bench") { return "Bench" }
        if name.contains("Dumbbell") { return "Dumbbell" }
        return nil
    }

    /// The entity carrying the mesh for the USD prim with this name.
    static func model(named name: String, in root: Entity) -> Entity? {
        if root.name == name {
            if root.components.has(ModelComponent.self) { return root }
            if let inside = models(in: root).first { return inside }
        }
        for child in root.children {
            if let found = model(named: name, in: child) { return found }
        }
        return nil
    }

    /// The first skinned model under an entity (a whole loaded file is one model).
    static func firstModel(in root: Entity) -> ModelEntity? {
        models(in: root).first { !(($0 as? ModelEntity)?.jointNames.isEmpty ?? true) } as? ModelEntity
    }

    private static func models(in root: Entity) -> [Entity] {
        var out: [Entity] = root.components.has(ModelComponent.self) ? [root] : []
        for child in root.children { out += models(in: child) }
        return out
    }
}

/// 3D Chip demonstrating an exercise on a mint card. Tap to pause; `interactive` adds drag-to-spin
/// (exercise screen): he turns on a turntable while the camera keeps the demo's framing. Reduce Motion shows a still pose mid-rep.
struct Chip3DView: View {
    let demo: Chip3DDemo
    var interactive = false

    @Environment(\.colorScheme) private var colorScheme
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @State private var model = Chip3DModel()

    var body: some View {
        ZStack {
            RoundedRectangle(cornerRadius: 20, style: .continuous)
                .fill(cardColor)
            sceneView
        }
        .aspectRatio(1.25, contentMode: .fit)
        .clipShape(RoundedRectangle(cornerRadius: 20, style: .continuous))
        .overlay(alignment: .bottomTrailing) {
            if model.isPaused, !reduceMotion {
                Image(systemName: "play.fill")
                    .font(.subheadline.weight(.bold))
                    .foregroundStyle(.white)
                    .frame(width: 36, height: 36)
                    .background(.black.opacity(0.35), in: Circle())
                    .padding(12)
                    .transition(.opacity)
                    .allowsHitTesting(false)
            }
        }
        .overlay {
            if model.failed {
                Image(systemName: "figure.strengthtraining.traditional")
                    .font(.largeTitle)
                    .foregroundStyle(.secondary)
            }
        }
        .animation(.snappy, value: model.isPaused)
        .accessibilityElement()
        .accessibilityLabel(demo.accessibilityLabel)
        .accessibilityAddTraits(.isImage)
        .accessibilityHint(reduceMotion ? "" : (model.isPaused ? "Double-tap to play." : "Double-tap to pause."))
        .accessibilityAction { model.togglePause() }
    }

    @ViewBuilder
    private var sceneView: some View {
        let view = RealityView { content in
            content.camera = .virtual
            await model.load(demo, into: &content, still: reduceMotion, dark: colorScheme == .dark)
        }
        if interactive {
            // Drag turns him on a turntable (the camera keeps its framing); a quick tap still pauses.
            view
                .contentShape(Rectangle())
                .gesture(DragGesture(minimumDistance: 6)
                    .onChanged { model.spin(by: $0.translation.width) }
                    .onEnded { _ in model.endSpin() })
                .simultaneousGesture(TapGesture().onEnded { model.togglePause() })
        } else {
            view
                .contentShape(Rectangle())
                .onTapGesture { model.togglePause() }
        }
    }

    private var cardColor: Color {
        colorScheme == .dark
            ? Color(red: 0.12, green: 0.24, blue: 0.22)
            : Color(red: 0.86, green: 0.95, blue: 0.92)
    }
}

/// Loads and plays one 3D Chip scene.
@Observable
@MainActor
final class Chip3DModel {
    var isPaused = false
    var failed = false
    @ObservationIgnored private var playback: [AnimationPlaybackController] = []
    @ObservationIgnored private var poseCopy: EventSubscription?
    @ObservationIgnored private var turntable: Entity?
    @ObservationIgnored private var angle: Float = 0
    @ObservationIgnored private var dragStartAngle: Float?

    /// Turns Chip (and his props) about the vertical axis by a horizontal drag distance in points.
    func spin(by dx: CGFloat) {
        if dragStartAngle == nil { dragStartAngle = angle }
        angle = (dragStartAngle ?? 0) + Float(dx) / 120
        turntable?.orientation = simd_quatf(angle: angle, axis: [0, 1, 0])
    }

    func endSpin() { dragStartAngle = nil }

    func load(_ demo: Chip3DDemo, into content: inout RealityViewCameraContent, still: Bool, dark: Bool) async {
        let stage = Entity()
        content.add(stage)

        // A soft floor disc to catch his shadow, a little deeper than the card.
        let floorColor = dark ? UIColor(red: 0.16, green: 0.31, blue: 0.28, alpha: 1)
                              : UIColor(red: 0.78, green: 0.91, blue: 0.87, alpha: 1)
        let floor = ModelEntity(mesh: .generateCylinder(height: 0.002, radius: 1.3),
                                materials: [SimpleMaterial(color: floorColor, roughness: 0.95, isMetallic: false)])
        floor.position.y = -0.001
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
        camera.camera.fieldOfViewInDegrees = 38
        camera.look(at: demo.camera.at, from: demo.camera.from, relativeTo: nil)
        stage.addChild(camera)

        do {
            let chip = try await Chip3DCache.entity(for: demo)
            let table = Entity()
            table.addChild(chip)
            stage.addChild(table)
            turntable = table
            let animSource = chip.findEntity(named: Chip3DCache.animPartName) ?? chip
            guard let animated = Self.firstAnimated(animSource), let animation = animated.availableAnimations.first else { return }
            playback = [animated.playAnimation(animation.repeat())]
            if let animPart = chip.findEntity(named: Chip3DCache.animPartName),
               let bodyPart = chip.findEntity(named: Chip3DCache.bodyPartName) {
                // Shared Chip: every frame the real body takes the stand-in's pose (same skeleton, same joint order).
                let standIn = Chip3DCache.firstModel(in: animPart)
                let real = Chip3DCache.firstModel(in: bodyPart)
                if let standIn, let real, standIn.jointNames == real.jointNames {
                    poseCopy = content.subscribe(to: SceneEvents.Update.self) { _ in
                        real.jointTransforms = standIn.jointTransforms
                    }
                }
            }
            if still {
                // Reduce Motion: a still pose partway through the rep.
                for controller in playback {
                    controller.time = animation.definition.duration * 0.4
                    controller.pause()
                }
            }
        } catch {
            failed = true
        }
    }

    func togglePause() {
        guard !playback.isEmpty else { return }
        for controller in playback { if isPaused { controller.resume() } else { controller.pause() } }
        isPaused.toggle()
    }

    private static func firstAnimated(_ entity: Entity) -> Entity? {
        if !entity.availableAnimations.isEmpty { return entity }
        for child in entity.children {
            if let found = firstAnimated(child) { return found }
        }
        return nil
    }
}

#Preview("Curl") {
    Chip3DView(demo: .curl).padding()
}

#Preview("Push-up") {
    Chip3DView(demo: .pushUp, interactive: true).padding()
}
