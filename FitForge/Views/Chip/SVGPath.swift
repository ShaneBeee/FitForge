import SwiftUI

/// Turns SVG path data ("M10 20 L30 40 C… Z") into a SwiftUI `Path`, so Chip's shapes can be
/// copied straight from his design file. Supports M L H V C S Q T A Z, absolute and relative.
enum SVGPath {

    static func path(_ data: String) -> Path {
        var tokens = Tokens(data)
        var path = Path()
        var current = CGPoint.zero
        var subpathStart = CGPoint.zero
        var lastCubicControl: CGPoint?
        var lastQuadControl: CGPoint?

        while let command = tokens.command() {
            let relative = command.isLowercase
            let upper = Character(command.uppercased())
            var first = true

            repeat {
                func point() -> CGPoint? {
                    guard let x = tokens.number(), let y = tokens.number() else { return nil }
                    return relative ? CGPoint(x: current.x + x, y: current.y + y) : CGPoint(x: x, y: y)
                }
                var cubicControl: CGPoint?
                var quadControl: CGPoint?

                switch upper {
                case "M":
                    guard let p = point() else { return path }
                    if first {
                        path.move(to: p)
                        subpathStart = p
                    } else {
                        path.addLine(to: p)   // extra pairs after a move are lines
                    }
                    current = p
                case "L":
                    guard let p = point() else { return path }
                    path.addLine(to: p)
                    current = p
                case "H":
                    guard let x = tokens.number() else { return path }
                    current = CGPoint(x: relative ? current.x + x : x, y: current.y)
                    path.addLine(to: current)
                case "V":
                    guard let y = tokens.number() else { return path }
                    current = CGPoint(x: current.x, y: relative ? current.y + y : y)
                    path.addLine(to: current)
                case "C":
                    guard let c1 = point(), let c2 = point(), let p = point() else { return path }
                    path.addCurve(to: p, control1: c1, control2: c2)
                    cubicControl = c2
                    current = p
                case "S":
                    let c1 = lastCubicControl.map { reflect($0, about: current) } ?? current
                    guard let c2 = point(), let p = point() else { return path }
                    path.addCurve(to: p, control1: c1, control2: c2)
                    cubicControl = c2
                    current = p
                case "Q":
                    guard let c = point(), let p = point() else { return path }
                    path.addQuadCurve(to: p, control: c)
                    quadControl = c
                    current = p
                case "T":
                    let c = lastQuadControl.map { reflect($0, about: current) } ?? current
                    guard let p = point() else { return path }
                    path.addQuadCurve(to: p, control: c)
                    quadControl = c
                    current = p
                case "A":
                    guard let rx = tokens.number(), let ry = tokens.number(), let rotation = tokens.number(),
                          let large = tokens.number(), let sweep = tokens.number(), let p = point()
                    else { return path }
                    addArc(to: &path, from: current, rx: rx, ry: ry, rotation: rotation,
                           largeArc: large != 0, sweep: sweep != 0, end: p)
                    current = p
                case "Z":
                    path.closeSubpath()
                    current = subpathStart
                default:
                    return path
                }
                lastCubicControl = cubicControl
                lastQuadControl = quadControl
                first = false
            } while upper != "Z" && tokens.nextIsNumber()
        }
        return path
    }

    private static func reflect(_ point: CGPoint, about center: CGPoint) -> CGPoint {
        CGPoint(x: 2 * center.x - point.x, y: 2 * center.y - point.y)
    }

    /// An SVG elliptical arc, drawn as up to four cubic curves (the SVG spec's own method).
    private static func addArc(to path: inout Path, from start: CGPoint, rx inRX: CGFloat, ry inRY: CGFloat,
                               rotation: CGFloat, largeArc: Bool, sweep: Bool, end: CGPoint) {
        guard start != end else { return }
        var rx = abs(inRX), ry = abs(inRY)
        guard rx > 0, ry > 0 else {
            path.addLine(to: end)
            return
        }
        let phi = rotation * .pi / 180
        let cosPhi = cos(phi), sinPhi = sin(phi)
        let dx = (start.x - end.x) / 2, dy = (start.y - end.y) / 2
        let x1 = cosPhi * dx + sinPhi * dy
        let y1 = -sinPhi * dx + cosPhi * dy

        let lambda = (x1 * x1) / (rx * rx) + (y1 * y1) / (ry * ry)
        if lambda > 1 {
            rx *= lambda.squareRoot()
            ry *= lambda.squareRoot()
        }
        let numerator = rx * rx * ry * ry - rx * rx * y1 * y1 - ry * ry * x1 * x1
        let denominator = rx * rx * y1 * y1 + ry * ry * x1 * x1
        var factor = denominator == 0 ? 0 : max(0, numerator / denominator).squareRoot()
        if largeArc == sweep { factor = -factor }
        let cxp = factor * rx * y1 / ry
        let cyp = -factor * ry * x1 / rx
        let cx = cosPhi * cxp - sinPhi * cyp + (start.x + end.x) / 2
        let cy = sinPhi * cxp + cosPhi * cyp + (start.y + end.y) / 2

        func angle(_ ux: CGFloat, _ uy: CGFloat, _ vx: CGFloat, _ vy: CGFloat) -> CGFloat {
            atan2(ux * vy - uy * vx, ux * vx + uy * vy)
        }
        let theta1 = angle(1, 0, (x1 - cxp) / rx, (y1 - cyp) / ry)
        var delta = angle((x1 - cxp) / rx, (y1 - cyp) / ry, (-x1 - cxp) / rx, (-y1 - cyp) / ry)
        if !sweep && delta > 0 { delta -= 2 * .pi }
        if sweep && delta < 0 { delta += 2 * .pi }

        let segments = max(1, Int((abs(delta) / (.pi / 2)).rounded(.up)))
        let step = delta / CGFloat(segments)
        let handle = 4 / 3 * tan(step / 4)

        func onEllipse(_ x: CGFloat, _ y: CGFloat) -> CGPoint {
            CGPoint(x: cx + rx * x * cosPhi - ry * y * sinPhi, y: cy + rx * x * sinPhi + ry * y * cosPhi)
        }
        var theta = theta1
        for _ in 0..<segments {
            let next = theta + step
            let c1 = onEllipse(cos(theta) - handle * sin(theta), sin(theta) + handle * cos(theta))
            let c2 = onEllipse(cos(next) + handle * sin(next), sin(next) - handle * cos(next))
            path.addCurve(to: onEllipse(cos(next), sin(next)), control1: c1, control2: c2)
            theta = next
        }
    }

    /// Reads commands and numbers out of path data ("M-22 0C-25-14…" included).
    private struct Tokens {
        private let chars: [Character]
        private var index = 0

        init(_ text: String) { chars = Array(text) }

        private mutating func skipSeparators() {
            while index < chars.count, chars[index] == " " || chars[index] == "," || chars[index].isNewline || chars[index] == "\t" {
                index += 1
            }
        }

        mutating func command() -> Character? {
            skipSeparators()
            guard index < chars.count, chars[index].isLetter else { return nil }
            defer { index += 1 }
            return chars[index]
        }

        mutating func nextIsNumber() -> Bool {
            skipSeparators()
            guard index < chars.count else { return false }
            let c = chars[index]
            return c.isNumber || c == "-" || c == "+" || c == "."
        }

        mutating func number() -> CGFloat? {
            skipSeparators()
            var text = ""
            var seenDot = false, seenExponent = false
            if index < chars.count, chars[index] == "-" || chars[index] == "+" {
                text.append(chars[index])
                index += 1
            }
            while index < chars.count {
                let c = chars[index]
                if c.isNumber {
                    text.append(c)
                } else if c == ".", !seenDot, !seenExponent {
                    seenDot = true
                    text.append(c)
                } else if c == "e" || c == "E", !seenExponent, !text.isEmpty {
                    seenExponent = true
                    text.append(c)
                    if index + 1 < chars.count, chars[index + 1] == "-" || chars[index + 1] == "+" {
                        index += 1
                        text.append(chars[index])
                    }
                } else {
                    break
                }
                index += 1
            }
            return Double(text).map { CGFloat($0) }
        }
    }
}
