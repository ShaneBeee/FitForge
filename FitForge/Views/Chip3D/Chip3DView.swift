import SwiftUI
import RealityKit

/// The exercises 3D Chip can demonstrate, each an animation file in Resources
/// (made with Meshy and Mixamo; see Tools/chip3d).
enum Chip3DDemo: String, CaseIterable, Identifiable {
    case curl, concentrationCurl, pushUp, bodyweightSquat, gobletSquat, deadHang, row, reverseLunge, dbReverseLunge, splitSquat, floorPress, benchPress, overheadPress, oneArmRow, chestSupportedRow, bulgarian, dbBulgarian, inclinePress, declinePress, seatedPress, lateralRaise, frontRaise, hammerCurl, arnoldPress, uprightRow, calfRaise, dbCalfRaise, jumpingJacks, bicycleCrunch, plank, burpee, farmersCarry, suitcaseCarry, kettlebellSwing, kbGobletSquat, pullUp, chinUp, pullUpNegative, scapularPullUp, hangingKneeRaise, hangingLegRaise, fly, inclineFly, skullCrusher, gluteBridge, dbGluteBridge, slGluteBridge, rdl, singleLegRDL, reverseFly, bandPullUp, bandedGluteBridge, closeGripPushUp, kneePushUp, pauseGobletSquat, declinePushUp, declinePlank, chairSitToStand, inclinePushUp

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
        case .lateralRaise: "Chip3DLateralRaise"
        case .frontRaise: "Chip3DFrontRaise"
        case .hammerCurl: "Chip3DHammerCurl"
        case .arnoldPress: "Chip3DArnoldPress"
        case .uprightRow: "Chip3DUprightRow"
        case .calfRaise: "Chip3DCalfRaise"
        case .dbCalfRaise: "Chip3DDBCalfRaise"
        case .jumpingJacks: "Chip3DJumpingJacks"
        case .bicycleCrunch: "Chip3DBicycleCrunch"
        case .plank: "Chip3DPlank"
        case .burpee: "Chip3DBurpee"
        case .farmersCarry: "Chip3DFarmersCarry"
        case .suitcaseCarry: "Chip3DSuitcaseCarry"
        case .kettlebellSwing: "Chip3DKettlebellSwing"
        case .kbGobletSquat: "Chip3DKBGobletSquat"
        case .pullUp: "Chip3DPullUp"
        case .chinUp: "Chip3DChinUp"
        case .pullUpNegative: "Chip3DPullUpNegative"
        case .scapularPullUp: "Chip3DScapularPullUp"
        case .hangingKneeRaise: "Chip3DHangingKneeRaise"
        case .hangingLegRaise: "Chip3DHangingLegRaise"
        case .fly: "Chip3DFly"
        case .inclineFly: "Chip3DInclineFly"
        case .skullCrusher: "Chip3DSkullCrusher"
        case .gluteBridge: "Chip3DGluteBridge"
        case .dbGluteBridge: "Chip3DDBGluteBridge"
        case .slGluteBridge: "Chip3DSLGluteBridge"
        case .rdl: "Chip3DRDL"
        case .singleLegRDL: "Chip3DSingleLegRDL"
        case .reverseFly: "Chip3DReverseFly"
        case .bandPullUp: "Chip3DBandPullUp"
        case .bandedGluteBridge: "Chip3DBandedGluteBridge"
        case .closeGripPushUp: "Chip3DCloseGripPushUp"
        case .kneePushUp: "Chip3DKneePushUp"
        case .pauseGobletSquat: "Chip3DPauseGobletSquat"
        case .declinePushUp: "Chip3DDeclinePushUp"
        case .declinePlank: "Chip3DDeclinePlank"
        case .chairSitToStand: "Chip3DChairSitToStand"
        case .inclinePushUp: "Chip3DInclinePushUp"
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
        case "lateral-raise": .lateralRaise
        case "front-raise": .frontRaise
        case "hammer-curl": .hammerCurl
        case "arnold-press": .arnoldPress
        case "upright-row": .uprightRow
        case "calf-raise": .calfRaise
        case "db-calf-raise": .dbCalfRaise
        case "jumping-jacks": .jumpingJacks
        case "bicycle-crunch": .bicycleCrunch
        case "plank": .plank
        case "burpees": .burpee
        case "farmers-carry": .farmersCarry
        case "suitcase-carry": .suitcaseCarry
        case "kettlebell-swing": .kettlebellSwing
        case "kettlebell-goblet-squat": .kbGobletSquat
        case "pull-up": .pullUp
        case "band-assisted-pull-up": .bandPullUp
        case "chin-up": .chinUp
        case "pull-up-negative": .pullUpNegative
        case "scapular-pull-up": .scapularPullUp
        case "hanging-knee-raise": .hangingKneeRaise
        case "hanging-leg-raise": .hangingLegRaise
        case "db-bench-fly": .fly
        case "db-incline-fly": .inclineFly
        case "db-floor-skull-crusher": .skullCrusher
        case "glute-bridge": .gluteBridge
        case "banded-glute-bridge": .bandedGluteBridge
        case "close-grip-push-up": .closeGripPushUp
        case "knee-push-up": .kneePushUp
        case "pause-goblet-squat": .pauseGobletSquat
        case "decline-push-up": .declinePushUp
        case "decline-plank": .declinePlank
        case "chair-sit-to-stand": .chairSitToStand
        case "incline-push-up": .inclinePushUp
        case "db-glute-bridge": .dbGluteBridge
        case "single-leg-glute-bridge": .slGluteBridge
        case "db-romanian-deadlift": .rdl
        case "single-leg-rdl": .singleLegRDL
        case "db-reverse-fly": .reverseFly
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
        case .benchPress: ([2.31, 1.34, 1.02], [-0.03, 0.54, -0.1])
        case .overheadPress: ([1.44, 1.25, 3.15], [0, 0.99, 0.06])
        case .oneArmRow: ([-2.29, 1.29, 1.14], [-0.01, 0.7, 0.4])   // his right side, where the dumbbell works
        case .chestSupportedRow: ([2.42, 1.26, 0.62], [-0.02, 0.62, -0.02])
        case .bulgarian: ([2.33, 1.38, 1.1], [0.17, 0.86, -0.49])
        case .dbBulgarian: ([2.33, 1.38, 1.1], [0.17, 0.86, -0.5])
        case .inclinePress: ([2.38, 1.23, 1.36], [0.01, 0.67, 0.22])
        case .declinePress: ([2.06, 1.34, 0.93], [-0.05, 0.61, 0.01])
        case .seatedPress: ([1.37, 1.19, 2.78], [0.03, 0.81, 0.1])
        case .lateralRaise: ([0.91, 1.11, 2.9], [0.02, 0.86, 0.04])
        case .frontRaise: ([2.38, 1.12, 1.96], [-0.03, 0.85, 0.18])
        case .hammerCurl: ([1.17, 1.13, 2.81], [0.01, 0.86, 0.07])
        case .arnoldPress: ([1.42, 1.15, 3.17], [-0.01, 0.99, 0.09])
        case .uprightRow: ([1.23, 1.15, 2.79], [-0.02, 0.87, 0.11])
        case .calfRaise: ([2.44, 1.09, 1.99], [0.02, 0.87, 0.01])
        case .dbCalfRaise: ([2.47, 1.09, 1.96], [0.04, 0.87, -0.02])
        case .jumpingJacks: ([0.95, 1.27, 3.13], [0.02, 0.96, 0.02])
        case .bicycleCrunch: ([1.61, 0.92, 0.86], [-0.06, 0.37, 0.14])
        case .plank: ([2.08, 0.75, 0.95], [0.03, 0.19, 0.18])
        case .burpee: ([3.37, 1.61, 2.17], [0, 1.05, 0.06])
        case .farmersCarry: ([2.36, 1.18, 2.0], [-0.02, 0.85, 0.05])
        case .suitcaseCarry: ([-2.31, 1.17, 1.97], [0.02, 0.86, 0.07])
        case .kettlebellSwing: ([2.56, 1.19, 1.9], [-0.06, 0.86, 0.42])
        case .kbGobletSquat: ([1.61, 1.33, 2.57], [0.01, 0.88, 0.08])
        case .pullUp: ([1.65, 1.52, 3.68], [0.02, 1.31, -0.03])
        case .chinUp: ([1.65, 1.52, 3.68], [0.01, 1.31, -0.02])
        case .pullUpNegative: ([1.65, 1.52, 3.68], [0.01, 1.31, -0.04])
        case .scapularPullUp: ([1.51, 1.4, 3.36], [0.03, 1.2, 0.01])
        case .hangingKneeRaise: ([1.51, 1.4, 3.36], [0.05, 1.2, 0.06])
        case .hangingLegRaise: ([1.51, 1.4, 3.36], [0.06, 1.2, 0.07])
        case .fly: ([2.35, 1.33, 0.9], [0.01, 0.53, -0.22])
        case .inclineFly: ([2.51, 1.28, 1.29], [0.05, 0.69, 0.1])
        case .skullCrusher: ([1.83, 1.08, 0.58], [-0.05, 0.33, -0.22])
        case .gluteBridge: ([1.82, 0.68, 0.5], [0, 0.17, -0.13])
        case .dbGluteBridge: ([1.8, 0.77, 0.5], [0, 0.26, -0.13])
        case .slGluteBridge: ([1.99, 0.97, 0.67], [-0.05, 0.39, -0.03])
        case .rdl: ([2.48, 1.26, 1.91], [-0.04, 0.88, 0.27])
        case .singleLegRDL: ([-2.89, 1.25, 1.23], [-0.05, 0.87, 0.25])
        case .reverseFly: ([1.37, 1.16, 2.22], [0.02, 0.74, 0.28])
        case .bandPullUp: ([1.65, 1.52, 3.68], [0.02, 1.31, -0.03])
        case .bandedGluteBridge: ([1.82, 0.68, 0.5], [0, 0.17, -0.13])
        case .closeGripPushUp: ([2.2, 0.85, 1.4], [0, 0.3, 0.05])
        case .kneePushUp: ([2.2, 0.85, 1.4], [0, 0.3, 0.05])
        case .pauseGobletSquat: ([1.63, 1.34, 2.56], [0.01, 0.88, 0.08])
        case .declinePushUp: ([2.69, 1.07, -0.07], [0.02, 0.32, -0.01])
        case .declinePlank: ([2.65, 1.05, -0.2], [-0.02, 0.36, -0.08])
        case .chairSitToStand: ([1.88, 1.44, 2.38], [-0.07, 0.88, 0.12])
        case .inclinePushUp: ([2.27, 1.2, 1.56], [0.01, 0.48, 0.02])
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
        case .lateralRaise: "Chip raising two dumbbells out to his sides"
        case .frontRaise: "Chip raising two dumbbells in front of him to shoulder height"
        case .hammerCurl: "Chip doing alternating hammer curls, palms facing in"
        case .arnoldPress: "Chip doing Arnold presses, turning his palms out as he presses up"
        case .uprightRow: "Chip pulling two dumbbells up to his chest, elbows high"
        case .calfRaise: "Chip rising up onto his toes"
        case .dbCalfRaise: "Chip rising up onto his toes holding dumbbells at his sides"
        case .jumpingJacks: "Chip doing jumping jacks"
        case .bicycleCrunch: "Chip on his back doing bicycle crunches, elbow to opposite knee"
        case .plank: "Chip holding a forearm plank"
        case .burpee: "Chip doing burpees: down to the floor, back up and jump"
        case .farmersCarry: "Chip walking with a dumbbell in each hand"
        case .suitcaseCarry: "Chip walking with one dumbbell in his right hand"
        case .kettlebellSwing: "Chip swinging a kettlebell between his legs and up to chest height"
        case .kbGobletSquat: "Chip doing goblet squats holding a kettlebell by its handle at his chest"
        case .pullUp: "Chip doing pull-ups, chest up to the bar"
        case .chinUp: "Chip doing chin-ups, palms facing him"
        case .pullUpNegative: "Chip lowering himself slowly from the top of a pull-up"
        case .scapularPullUp: "Chip hanging and pulling his shoulders down, arms straight"
        case .hangingKneeRaise: "Chip hanging from the bar lifting his knees to hip height"
        case .hangingLegRaise: "Chip hanging from the bar lifting straight legs to hip height"
        case .fly: "Chip on a flat bench opening his arms wide with dumbbells and bringing them back together over his chest"
        case .inclineFly: "Chip on an incline bench opening his arms wide with dumbbells and bringing them back together"
        case .skullCrusher: "Chip lying on the floor lowering two dumbbells beside his head by bending his elbows"
        case .gluteBridge: "Chip on his back lifting his hips into a bridge"
        case .dbGluteBridge: "Chip lifting his hips into a bridge with a dumbbell across his hips"
        case .slGluteBridge: "Chip lifting his hips into a bridge on one leg, the other held straight"
        case .rdl: "Chip doing Romanian deadlifts, hinging at the hips with dumbbells sliding down his thighs"
        case .singleLegRDL: "Chip on his left leg, tipping forward as his right leg lifts behind him, a dumbbell in his right hand"
        case .reverseFly: "Chip bent forward raising two dumbbells out wide to shoulder height"
        case .bandPullUp: "Chip doing pull-ups with a band looped over the bar and under his right foot, helping him up"
        case .bandedGluteBridge: "Chip lifting his hips into a bridge with a mini band around his thighs above the knees"
        case .closeGripPushUp: "Chip doing push-ups with his hands close together under his chest, elbows tucked in by his sides"
        case .kneePushUp: "Chip doing push-ups from his knees, shins raised off the floor"
        case .pauseGobletSquat: "Chip doing goblet squats, holding still at the bottom before standing up"
        case .declinePushUp: "Chip doing push-ups with his feet up on a chair"
        case .declinePlank: "Chip holding a forearm plank with his feet up on a chair"
        case .chairSitToStand: "Chip slowly sitting down until he just touches the chair behind him, then standing back up"
        case .inclinePushUp: "Chip doing push-ups with his hands on the edge of a bench"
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
    /// Loads already under way, so a preload and a view asking for the same demo share one load.
    private static var inFlight: [Chip3DDemo: Task<Entity, Error>] = [:]
    private static var sharedTask: Task<Void, Never>?
    private static var bodyFile: Entity?
    private static var propMaterials: [String: any RealityKit.Material] = [:]

    /// A fresh copy of the demo's scene, ready to add to a view.
    static func entity(for demo: Chip3DDemo) async throws -> Entity {
        try await template(for: demo).clone(recursive: true)
    }

    /// Loads these demos ahead of time, one after another in the order given (a workout's exercises, from the
    /// current one on), so each is ready before its exercise comes up. Already-loaded demos cost nothing.
    static func preload(_ demos: [Chip3DDemo]) async {
        var seen = Set<Chip3DDemo>()
        for demo in demos where seen.insert(demo).inserted {
            if Task.isCancelled { return }
            _ = try? await template(for: demo)
        }
    }

    /// The loaded scene for a demo, kept for the rest of the app's run; views get clones of it.
    private static func template(for demo: Chip3DDemo) async throws -> Entity {
        if let template = loaded[demo] { return template }
        if let running = inFlight[demo] { return try await running.value }
        let task = Task { @MainActor () throws -> Entity in
            if Chip3DCache.useShared, let shared = try? await Chip3DCache.sharedScene(for: demo) { return shared }
            return try await Entity(named: demo.file)
        }
        inFlight[demo] = task
        defer { inFlight[demo] = nil }
        let template = try await task.value
        loaded[demo] = template
        return template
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
        if let sharedTask { return await sharedTask.value }
        let task = Task { @MainActor in await Chip3DCache.loadSharedFiles() }
        sharedTask = task
        await task.value
    }

    private static func loadSharedFiles() async {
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

    /// Gives each prop mesh (LeftDumbbell, Dumbbell0, Bench, InclineBench, Chair...) its shared textured material.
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

    /// Which shared prop a mesh is, from its name (LeftDumbbell, Dumbbell0, Bench, InclineBench, Chair...).
    private static func propKey(_ name: String) -> String? {
        if name.contains("InclineBench") { return "InclineBench" }
        if name.contains("Bench") { return "Bench" }
        if name.contains("Dumbbell") { return "Dumbbell" }
        if name.contains("Chair") { return "Chair" }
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
        floor.position = [demo.camera.at.x, -0.001, demo.camera.at.z]   // under the middle of the scene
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
            // Spin around the middle of the whole scene (Chip and any bench or bar), not the spot he stands on:
            // the point the camera looks at, down on the floor.
            let pivot = SIMD3<Float>(demo.camera.at.x, 0, demo.camera.at.z)
            let table = Entity()
            table.position = pivot
            chip.position = -pivot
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
