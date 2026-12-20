import Foundation
import RealityKit
import simd

/// Poses 3D Chip's skeleton (Meshy's Mixamo-style rig in Chip3D.usdz) by telling bones which way to point,
/// the same idea as 2D Chip's joint angles. Works in the model's own space, so it doesn't care how the
/// file was scaled or which axis it calls "up": directions are written in Chip's own terms
/// (x = his left, y = up, z = forward) and converted with `basis`.
@MainActor
final class Chip3DRig {
    /// What a joint should do this frame.
    enum Aim {
        /// Point the bone (joint → its first child) this way, in model space.
        case direction(SIMD3<Float>)
        /// Rotate the joint by this much from its rest pose, in model space (children follow).
        case rotation(simd_quatf)
        /// Give the joint exactly this orientation in model space (direction and twist).
        case orientation(simd_quatf)
    }

    /// Chip's own axes in model space.
    struct Basis {
        var left: SIMD3<Float>, up: SIMD3<Float>, forward: SIMD3<Float>

        func v(_ x: Float, _ y: Float, _ z: Float) -> SIMD3<Float> { left * x + up * y + forward * z }

        /// A rotation of `degrees` about an axis given in Chip's terms.
        func rotation(_ degrees: Float, _ x: Float, _ y: Float, _ z: Float) -> simd_quatf {
            simd_quatf(angle: degrees * .pi / 180, axis: simd_normalize(v(x, y, z)))
        }

        /// The same orientation reflected to Chip's other side (left ↔ right).
        func mirrored(_ q: simd_quatf) -> simd_quatf {
            let v = q.imag
            let m = 2 * simd_dot(v, left) * left - v
            return simd_quatf(ix: m.x, iy: m.y, iz: m.z, r: q.real)
        }
    }

    let model: ModelEntity
    let names: [String]                 // short names, e.g. "RightForeArm"
    let parents: [Int?]
    let rest: [Transform]
    private let restWorld: [simd_float4x4]
    private let restWorldRotation: [simd_quatf]
    private let firstChild: [Int?]
    private let lookup: [String: Int]
    private(set) var basis = Basis(left: [1, 0, 0], up: [0, 1, 0], forward: [0, 0, 1])
    /// Model units per metre (Mixamo rigs are often in centimetres).
    private(set) var unit: Float = 1

    /// Positions worked out during the current `apply`, in model space.
    private(set) var current: [simd_float4x4]

    init?(root: Entity) {
        guard let model = Self.findSkinnedModel(root) else { return nil }
        let paths = model.jointNames
        var byPath: [String: Int] = [:]
        for (i, path) in paths.enumerated() { byPath[path] = i }
        let parentList: [Int?] = paths.map { path in
            guard let slash = path.lastIndex(of: "/") else { return nil }
            return byPath[String(path[..<slash])]
        }
        let shortNames = paths.map(Self.shortName)
        let restTransforms = model.jointTransforms

        var world = [simd_float4x4](repeating: matrix_identity_float4x4, count: paths.count)
        var worldRotation = [simd_quatf](repeating: simd_quatf(ix: 0, iy: 0, iz: 0, r: 1), count: paths.count)
        var children = [Int?](repeating: nil, count: paths.count)
        for i in paths.indices {
            let parentWorld = parentList[i].map { world[$0] } ?? matrix_identity_float4x4
            world[i] = parentWorld * restTransforms[i].matrix
            worldRotation[i] = (parentList[i].map { worldRotation[$0] } ?? simd_quatf(ix: 0, iy: 0, iz: 0, r: 1)) * restTransforms[i].rotation
            if let p = parentList[i], children[p] == nil { children[p] = i }
        }
        var nameIndex: [String: Int] = [:]
        for (i, name) in shortNames.enumerated() where nameIndex[name] == nil { nameIndex[name] = i }

        self.model = model
        parents = parentList
        names = shortNames
        rest = restTransforms
        restWorld = world
        restWorldRotation = worldRotation
        firstChild = children
        current = world
        lookup = nameIndex

        // Chip's axes from his own rest pose: hips → head is up, right shoulder → left shoulder is left.
        if let hips = lookup["Hips"], let head = lookup["Head"], let leftArm = lookup["LeftArm"], let rightArm = lookup["RightArm"] {
            let up = simd_normalize(Self.position(world[head]) - Self.position(world[hips]))
            var left = Self.position(world[leftArm]) - Self.position(world[rightArm])
            left = simd_normalize(left - simd_dot(left, up) * up)
            basis = Basis(left: left, up: up, forward: simd_normalize(simd_cross(left, up)))
            unit = simd_length(Self.position(world[head]) - Self.position(world[hips])) / 0.62
        }
    }

    func index(_ name: String) -> Int? { lookup[name] }

    func restPosition(_ name: String) -> SIMD3<Float> {
        guard let i = lookup[name] else { return .zero }
        return Self.position(restWorld[i])
    }

    func position(_ name: String) -> SIMD3<Float> {
        guard let i = lookup[name] else { return .zero }
        return Self.position(current[i])
    }

    /// Bone length from a joint to its first child, at rest.
    func length(_ name: String) -> Float {
        guard let i = lookup[name], let c = firstChild[i] else { return 0 }
        return simd_length(Self.position(restWorld[c]) - Self.position(restWorld[i]))
    }

    /// Where a joint sits this frame before its own rotation (its parent has already been posed).
    func pivot(_ i: Int) -> SIMD3<Float> {
        let parentWorld = parents[i].map { current[$0] } ?? matrix_identity_float4x4
        return Self.position(parentWorld * rest[i].matrix)
    }

    /// A joint's orientation in model space at rest.
    func restOrientation(_ name: String) -> simd_quatf {
        guard let i = lookup[name] else { return simd_quatf(ix: 0, iy: 0, iz: 0, r: 1) }
        return restWorldRotation[i]
    }

    /// Which way a bone points at rest, in model space.
    func restDirection(_ name: String) -> SIMD3<Float> {
        guard let i = lookup[name] else { return basis.up }
        return restDirection(i)
    }

    func reset() {
        model.jointTransforms = rest
        current = restWorld
    }

    /// Poses the skeleton. `aim` is asked about each joint, parents before children; joints it skips
    /// keep their rest pose relative to their parent.
    func apply(_ aim: (String, Int) -> Aim?) {
        var transforms = rest
        var delta = [simd_quatf](repeating: simd_quatf(ix: 0, iy: 0, iz: 0, r: 1), count: names.count)
        var worldRotation = restWorldRotation
        for i in names.indices {
            let parentDelta = parents[i].map { delta[$0] } ?? simd_quatf(ix: 0, iy: 0, iz: 0, r: 1)
            switch aim(names[i], i) {
            case .direction(let target):
                delta[i] = simd_quatf(from: restDirection(i), to: simd_normalize(target))
            case .rotation(let rotation):
                delta[i] = rotation
            case .orientation(let orientation):
                delta[i] = orientation * restWorldRotation[i].inverse
            case nil:
                delta[i] = parentDelta
            }
            worldRotation[i] = delta[i] * restWorldRotation[i]
            let parentRotation = parents[i].map { worldRotation[$0] } ?? simd_quatf(ix: 0, iy: 0, iz: 0, r: 1)
            transforms[i].rotation = parentRotation.inverse * worldRotation[i]
            let parentWorld = parents[i].map { current[$0] } ?? matrix_identity_float4x4
            current[i] = parentWorld * transforms[i].matrix
        }
        model.jointTransforms = transforms
    }

    /// Two-bone reach (shoulder → elbow → wrist, or hip → knee → ankle). Returns which way each bone
    /// should point; `pole` is roughly where the elbow or knee should stick out.
    static func reach(from start: SIMD3<Float>, to target: SIMD3<Float>, upper: Float, lower: Float,
                      pole: SIMD3<Float>) -> (upper: SIMD3<Float>, lower: SIMD3<Float>) {
        let toTarget = target - start
        let direction = simd_normalize(toTarget)
        let distance = min(max(simd_length(toTarget), 0.0001), upper + lower - 0.0001)
        let cosine = min(1, max(-1, (upper * upper + distance * distance - lower * lower) / (2 * upper * distance)))
        var side = pole - simd_dot(pole, direction) * direction
        if simd_length(side) < 0.0001 { side = simd_cross(direction, [0, 0, 1]) }
        side = simd_normalize(side)
        let elbow = start + upper * (cosine * direction + (1 - cosine * cosine).squareRoot() * side)
        let end = start + direction * distance
        return (simd_normalize(elbow - start), simd_normalize(end - elbow))
    }

    private func restDirection(_ i: Int) -> SIMD3<Float> {
        if let c = firstChild[i] {
            let d = Self.position(restWorld[c]) - Self.position(restWorld[i])
            if simd_length(d) > 0.000_001 { return simd_normalize(d) }
        }
        return parents[i].map(restDirection) ?? basis.up
    }

    private static func position(_ m: simd_float4x4) -> SIMD3<Float> { SIMD3(m.columns.3.x, m.columns.3.y, m.columns.3.z) }

    /// "root/mixamorig_Hips/mixamorig_Spine" → "Spine".
    private static func shortName(_ path: String) -> String {
        let last = path.split(separator: "/").last.map(String.init) ?? path
        guard let range = last.range(of: "mixamorig") else { return last }
        var name = String(last[range.upperBound...])
        while let first = name.first, first == "_" || first == ":" { name.removeFirst() }
        return name
    }

    private static func findSkinnedModel(_ entity: Entity) -> ModelEntity? {
        if let model = entity as? ModelEntity, !model.jointNames.isEmpty { return model }
        for child in entity.children {
            if let found = findSkinnedModel(child) { return found }
        }
        return nil
    }
}
