import SwiftUI

/// Which demo Chip performs.
enum ChipDemo {
    case curl
    case hammerCurl
    case dumbbellSquat

    /// The demo for an exercise, if Chip knows it.
    static func forExercise(_ id: String) -> ChipDemo? {
        switch id {
        case "db-curl": .curl
        case "hammer-curl": .hammerCurl
        case "db-squat": .dumbbellSquat
        default: nil
        }
    }

    var accessibilityLabel: String {
        switch self {
        case .curl: "Chip doing a dumbbell curl. His biceps light up as they work."
        case .hammerCurl: "Chip doing a hammer curl, palms facing in. His biceps light up as they work."
        case .dumbbellSquat: "Chip doing a dumbbell squat, seen from the side. His thighs light up at the bottom."
        }
    }
}

/// Draws Chip, FitForge's exercise demo character, in a 680 × 545 space (his design file's viewBox).
///
/// Every pose comes from one number, `p`: 0 is the start of a rep, 1 is peak effort.
/// The shapes are the design file's SVG paths, unchanged, apart from the younger haircut.
enum ChipDrawing {
    static let size = CGSize(width: 680, height: 545)

    static func draw(_ demo: ChipDemo, p: Double, dark: Bool, in context: GraphicsContext, size: CGSize) {
        var c = context
        c.scaleBy(x: size.width / Self.size.width, y: size.height / Self.size.height)
        switch demo {
        case .curl: Front.drawCurl(c, p: p, hammer: false, dark: dark)
        case .hammerCurl: Front.drawCurl(c, p: p, hammer: true, dark: dark)
        case .dumbbellSquat: Side.drawSquat(c, p: p, dark: dark)
        }
    }

    // MARK: - Colours

    fileprivate enum Ink {
        static let skin: UInt32 = 0xD99A6C
        static let skinShade: UInt32 = 0xB97A4E
        static let armSkin: UInt32 = 0xD08F61
        static let forearm: UInt32 = 0xDDA074
        static let pecs: UInt32 = 0xE5AC80
        static let ear: UInt32 = 0xC98859
        static let hair: UInt32 = 0x3A2719
        static let hairFade: UInt32 = 0x8F6446
        static let hairTexture: UInt32 = 0x6A4A30
        static let eye: UInt32 = 0x24180F
        static let mouth: UInt32 = 0x8A4F30
        static let shorts: UInt32 = 0x1D8A7A
        static let shortsDark: UInt32 = 0x14665A
        static let glow: UInt32 = 0xF2A93B
        static let plate: UInt32 = 0x24343B
        static let bar: UInt32 = 0x8A979C
    }

    /// The card behind Chip: light mint, or a deeper mint in dark mode.
    fileprivate static func background(_ c: GraphicsContext, dark: Bool, shadowX: CGFloat, shadowRX: CGFloat) {
        c.fill(Path(CGRect(origin: .zero, size: size)), dark ? 0x1E3531 : 0xDCEFEA)
        c.fill(Path(ellipseIn: CGRect(x: 145, y: 80, width: 390, height: 390)), dark ? 0x26453F : 0xC3E2DA)
        c.fill(Path(ellipseIn: CGRect(x: shadowX - shadowRX, y: 490, width: shadowRX * 2, height: 20)), dark ? 0x33594F : 0x9CC9BE)
    }

    fileprivate static func P(_ d: String) -> Path { SVGPath.path(d) }
}

// MARK: - Drawing helpers

fileprivate extension GraphicsContext {
    func fill(_ path: Path, _ hex: UInt32, opacity: Double = 1) {
        var c = self
        c.opacity *= opacity
        c.fill(path, with: .color(Color(chipHex: hex)))
    }

    func line(_ path: Path, _ hex: UInt32, width: CGFloat, opacity: Double = 1) {
        var c = self
        c.opacity *= opacity
        c.stroke(path, with: .color(Color(chipHex: hex)),
                 style: StrokeStyle(lineWidth: width, lineCap: .round, lineJoin: .round))
    }

    /// SVG's translate(x y) rotate(degrees).
    func moved(_ x: Double, _ y: Double, rotated degrees: Double = 0) -> GraphicsContext {
        var c = self
        c.translateBy(x: x, y: y)
        if degrees != 0 { c.rotate(by: .degrees(degrees)) }
        return c
    }
}

fileprivate extension Color {
    init(chipHex hex: UInt32) {
        self.init(red: Double((hex >> 16) & 0xFF) / 255,
                  green: Double((hex >> 8) & 0xFF) / 255,
                  blue: Double(hex & 0xFF) / 255)
    }
}

// MARK: - Front view (curls)

private enum Front {
    typealias Ink = ChipDrawing.Ink
    static let P = ChipDrawing.P

    // Leg (drawn twice, the second mirrored)
    static let leg = P("M297 335 C296 360 304 378 305 392 C298 410 302 435 309 462 L325 462 C328 440 334 415 328 392 C332 375 336 355 336 335Z")
    static let knee = P("M308 388 C312 396 321 396 325 388")
    static let sock = P("M303 444 Q317 448 329 444 L327 462 L306 462Z")
    static let shoe = P("M306 456 Q316 460 327 456 L330 474 C330 481 295 481 294 476 C295 468 304 466 306 456Z")

    // Body
    static let torso = P("M326 92 L326 108 C324 118 305 123 288 128 C282 140 290 165 294 180 C296 205 306 225 308 245 C306 258 303 268 302 280 L378 280 C377 268 374 258 372 245 C374 225 384 205 386 180 C390 165 398 140 392 128 C375 123 356 118 354 108 L354 92Z")
    static let neckShade = P("M326 96 C332 106 348 106 354 96 L354 106 C347 114 333 114 326 106Z")
    static let pecs = P("M338 140 C320 132 302 138 295 152 C296 172 314 182 338 173Z M342 140 C360 132 378 138 385 152 C384 172 366 182 342 173Z")
    static let pecLines = P("M297 164 C304 178 322 181 338 173 M383 164 C376 178 358 181 342 173")
    static let absLines = P("M324 203 C329 206 334 206 337 204 M356 203 C351 206 346 206 343 204 M325 224 C330 227 334 227 337 225 M355 224 C350 227 346 227 343 225")
    static let collar = P("M315 129 L332 133 M365 129 L348 133")
    static let chestHair = P("M340 141 C333 136 327 142 321 141 C318 146 312 147 312 153 C315 157 318 158 320 163 C325 164 328 169 333 170 C336 175 336 184 340 194 C344 184 344 175 347 170 C352 169 355 164 360 163 C362 158 365 157 368 153 C368 147 362 146 359 141 C353 142 347 136 340 141Z M340 234 C335 244 334 254 331 266 L349 266 C346 254 345 244 340 234Z")
    static let chestCurls = P("M322 146 q4 0 4 4 M331 143 q4 1 3 5 M345 143 q4 1 3 5 M355 146 q4 0 3 4 M316 152 q4 0 4 4 M326 154 q4 0 4 4 M337 150 q4 1 3 5 M349 153 q4 1 3 5 M360 152 q4 1 2 4 M332 162 q4 0 4 4 M343 161 q4 1 3 5 M338 171 q4 1 3 5 M338 181 q3 1 2 4 M338 245 q3 1 2 5 M336 255 q4 1 3 5 M343 254 q3 1 2 5")
    static let shorts = P("M302 266 L378 266 C384 295 387 325 387 350 Q365 354 344 350 L340 314 L336 350 Q315 354 293 350 C293 325 296 295 302 266Z")
    static let waistband = P("M302 264 Q340 269 378 264 L380 276 Q340 281 300 276Z")

    // Head
    static let ears = P("M310 75 A6 6 0 1 0 322 75 A6 6 0 1 0 310 75Z M358 75 A6 6 0 1 0 370 75 A6 6 0 1 0 358 75Z")
    static let face = P("M317 62 C317 42 363 42 363 62 L362 80 C360 94 350 102 340 102 C330 102 320 94 318 80Z")
    static let hairSides = P("M317.3 54 L317.1 69.5 C318.6 68 320.2 66.5 321.6 64.5 L323 54Z M362.7 54 L362.9 69.5 C361.4 68 359.8 66.5 358.4 64.5 L357 54Z")
    static let hair = P("M317 61.5 C314 45 327 37 342 37 C357 37 367 45 363 61.5 L358 57 C357 55.5 356 55 355 55 L351 51 L347 56 L342 51 L337 56 L332 51 L328 56 C326 55 324 55.5 322 57 L317 61.5Z")
    static let hairTexture = P("M328 43 C333 40 337 40 341 42 M344 41 C349 39 353 40 357 43 M333 48 L336 45 M346 48 L349 45")
    static let brows = P("M325 64 L334 63 M346 63 L355 64")
    static let eyes = P("M327.5 71 A2.5 2.5 0 1 0 332.5 71 A2.5 2.5 0 1 0 327.5 71Z M347.5 71 A2.5 2.5 0 1 0 352.5 71 A2.5 2.5 0 1 0 347.5 71Z")
    static let nose = P("M340 72 L338 80 L342 80")
    static let mouth = P("M335 95 C338 97.5 342 97.5 345 95")
    static let moustache = P("M340 84 C335 81 326 84 322 92 C329 94 336 93 340 90 C344 93 351 94 358 92 C354 84 345 81 340 84Z")

    // Arm (drawn twice, the second mirrored)
    static let upperArm = P("M290 126 C272 126 264 142 266 160 C262 180 262 198 265 212 A12 12 0 0 0 289 212 C294 196 296 178 296 160 C298 140 298 130 290 126Z")
    static let armLine = P("M268 160 C274 152 284 152 292 162")
    static let biceps = Path(ellipseIn: CGRect(x: 268, y: 164, width: 22, height: 40))
    static let forearm = P("M264 212 C259 228 264 250 270 276 L284 276 C290 250 294 228 290 212 C286 202 268 202 264 212Z")
    static let bar = Path(CGRect(x: 255, y: 279, width: 44, height: 7))
    static let plates = P("M241 272 L246 267 L255 267 L260 272 L260 293 L255 298 L246 298 L241 293Z M294 272 L299 267 L308 267 L313 272 L313 293 L308 298 L299 298 L294 293Z")
    static let hand = Path(roundedRect: CGRect(x: 266, y: 273, width: 22, height: 19), cornerRadius: 7)
    static let fingers = P("M272 278 L272 287 M277 278 L277 287 M282 278 L282 287")

    static func drawCurl(_ root: GraphicsContext, p: Double, hammer: Bool, dark: Bool) {
        ChipDrawing.background(root, dark: dark, shadowX: 340, shadowRX: 100)

        let c = root.moved(0, 21)
        var mirrored = c
        mirrored.translateBy(x: 680, y: 0)
        mirrored.scaleBy(x: -1, y: 1)

        drawLeg(c)
        drawLeg(mirrored)

        c.fill(torso, Ink.skin)
        c.fill(neckShade, Ink.skinShade)
        c.fill(pecs, Ink.pecs)
        c.line(pecLines, Ink.skinShade, width: 2)
        c.line(absLines, Ink.skinShade, width: 2, opacity: 0.5)
        c.line(collar, Ink.skinShade, width: 2, opacity: 0.6)
        c.fill(chestHair, Ink.hair, opacity: 0.3)
        c.line(chestCurls, Ink.hair, width: 1.5, opacity: 0.75)
        c.fill(shorts, Ink.shorts)
        c.fill(waistband, Ink.shortsDark)

        c.fill(ears, Ink.ear)
        c.fill(face, Ink.skin)
        c.fill(hairSides, Ink.hairFade)
        c.fill(hair, Ink.hair)
        c.line(hairTexture, Ink.hairTexture, width: 1.8)
        c.line(brows, Ink.hair, width: 2.5)
        c.fill(eyes, Ink.eye)
        c.line(nose, Ink.skinShade, width: 2)
        c.line(mouth, Ink.mouth, width: 2)
        c.fill(moustache, Ink.hair)

        drawArm(c, p: p, hammer: hammer)
        drawArm(mirrored, p: p, hammer: hammer)
    }

    private static func drawLeg(_ c: GraphicsContext) {
        c.fill(leg, Ink.skin)
        c.line(knee, Ink.skinShade, width: 2)
        c.fill(sock, 0xFFFFFF)
        c.fill(shoe, Ink.plate)
    }

    private static func drawArm(_ c: GraphicsContext, p: Double, hammer: Bool) {
        c.fill(upperArm, Ink.armSkin)
        c.line(armLine, Ink.skinShade, width: 2)
        c.fill(biceps, Ink.glow, opacity: 0.3 + 0.7 * p)

        // The forearm swings toward the viewer: squashed from the elbow, then flipped above it.
        var forearmContext = c
        forearmContext.translateBy(x: 0, y: 212)
        forearmContext.scaleBy(x: 1, y: 1 - 1.8 * p)
        forearmContext.translateBy(x: 0, y: -212)
        forearmContext.fill(forearm, Ink.forearm)

        var bell = c
        bell.translateBy(x: 0, y: -126 * p)
        if hammer {
            // Hammer grip: palms in, so the dumbbell stands upright in the hand.
            bell.translateBy(x: 277, y: 282.5)
            bell.rotate(by: .degrees(90))
            bell.translateBy(x: -277, y: -282.5)
        }
        bell.fill(bar, Ink.bar)
        bell.fill(plates, Ink.plate)
        bell.fill(hand, Ink.skin)
        bell.line(fingers, Ink.skinShade, width: 1.5)
    }
}

// MARK: - Side view (squat)

private enum Side {
    typealias Ink = ChipDrawing.Ink
    static let P = ChipDrawing.P

    /// Near leg in full colour; the far leg is darker and has no muscle glow.
    struct LegColors {
        let skin: UInt32, sock: UInt32, boot: UInt32, sole: UInt32, shorts: UInt32
        let showsGlow: Bool
        static let near = LegColors(skin: Ink.skin, sock: 0xFFFFFF, boot: Ink.plate, sole: 0xF4F7F6, shorts: Ink.shorts, showsGlow: true)
        static let far = LegColors(skin: Ink.skinShade, sock: 0xD5DEDB, boot: 0x16232A, sole: 0xB9C6C2, shorts: Ink.shortsDark, showsGlow: false)
    }

    // Arm and dumbbell (near; the far one uses darker colours)
    static let arm = P("M0 -16 C-18 -16 -19 10 -15 28 C-14 45 -11 55 -9 66 C-13 85 -8 105 -6 124 L6 124 C9 105 13 85 9 66 C13 50 16 35 15 20 C18 0 14 -16 0 -16Z")
    static let armLine = P("M-11 24 C-5 31 5 31 11 24")
    static let bar = Path(CGRect(x: -22, y: 127, width: 44, height: 7))
    static let plates = P("M-36 120 L-31 115 L-22 115 L-17 120 L-17 141 L-22 146 L-31 146 L-36 141Z M17 120 L22 115 L31 115 L36 120 L36 141 L31 146 L22 146 L17 141Z")
    static let hand = Path(roundedRect: CGRect(x: -11, y: 121, width: 22, height: 19), cornerRadius: 7)
    static let fingers = P("M-5 126 L-5 135 M0 126 L0 135 M5 126 L5 135")

    // Head (around the neck), with the textured crop and faded back
    static let neck = P("M-13 12 L-8 -25 L12 -28 C11 -14 11 -6 11 4 Q0 20 -13 12Z")
    static let neckShade = P("M-6 -21 C0 -10 8 -10 12 -14 L12 -24Z")
    static let face = P("M-20 -50 C-22 -78 22 -82 25 -58 L25 -50 L32 -42 L26 -39 L26 -32 C26 -22 16 -18 6 -19 C-6 -22 -16 -30 -20 -50Z")
    static let hairFade = P("M-20.8 -59 L2.2 -59 L1.6 -54.5 C0 -51 -4 -49 -7 -46 C-10 -42 -13 -40 -16.9 -39.4 C-18.5 -43 -19.6 -46.5 -20 -50 L-20.8 -59Z")
    static let hair = P("M-20.6 -55 C-23 -72 -10 -80 7 -80 C21 -80 29 -73 27 -64 L24 -66 L21 -61 L18 -65 L14 -60 L10 -64 C6 -64 4 -62 3 -58 L2 -54 C-6 -55 -13 -55 -20.6 -55Z")
    static let hairTexture = P("M-6 -73 C0 -76 6 -76 11 -74 M-11 -66 C-5 -69 2 -69 7 -67")
    static let ear = Path(ellipseIn: CGRect(x: -8, y: -50, width: 12, height: 12))
    static let eye = Path(ellipseIn: CGRect(x: 14.5, y: -53.5, width: 5, height: 5))
    static let brow = P("M12 -58 L22 -58")
    static let mouth = P("M18 -25.5 L24 -26")
    static let moustache = P("M29 -38 C20 -40 13 -36 10 -28 C17 -27 27 -28 31 -33Z")

    // Torso (around the hip)
    static let torso = P("M-22 0 C-25 -14 -19 -26 -19 -38 C-19 -56 -31 -70 -31 -94 C-31 -118 -22 -134 -8 -139 C0 -142 10 -141 16 -137 C28 -128 37 -110 33 -92 C30 -72 21 -50 21 -20 L20 0Z")
    static let torsoLines = P("M32 -90 C27 -80 18 -78 10 -81 M20 -58 L13 -58 M18 -40 L11 -40")
    static let chestHair = P("M22 -131 C28 -122 34 -108 32.5 -92 L30 -82 L23 -84 C20 -90 17 -93 17 -99 C13 -104 17 -110 14 -115 C17 -120 18 -126 22 -131Z")
    static let chestCurls = P("M22 -122 q4 0 4 4 M19 -113 q4 0 4 4 M25 -114 q4 1 4 4 M20 -103 q4 0 4 4 M26 -105 q4 1 4 4 M23 -94 q4 0 4 4 M28 -97 q3 1 3 4")
    static let shortsTop = P("M-22 -20 C-25 -14 -26 -7 -26 0 A26 26 0 0 0 26 0 C26 -7 24 -14 21 -20Z")
    static let waistSkin = P("M-19 -38 C-19 -32 -21 -28 -22 -22 L21.5 -22 L21 -38Z")

    // Leg
    static let shin = P("M-13 0 A13 13 0 0 1 13 0 C15 30 12 62 10 95 L-9 95 C-9 78 -17 62 -20 42 C-22 24 -16 12 -13 0Z")
    static let sock = P("M-13 74 Q0 79 12 74 L10 95 A10 10 0 0 1 -10 95Z")
    static let boot = P("M315 436 Q329 443 344 433 C349 447 371 449 376 458 Q378 464 376 466 L313 466 C309 456 312 446 315 436Z")
    static let sole = P("M312 463 L377 463 Q377 469 371 469 L316 469 Q312 469 312 463Z")
    static let thigh = P("M-21 0 C-24 35 -17 70 -13 100 A13 13 0 0 0 13 100 C20 70 23 35 20 0Z")
    static let quads = Path(ellipseIn: CGRect(x: -3, y: 48, width: 18, height: 44))
    static let legShorts = P("M-26 0 A26 26 0 0 1 26 0 C26 18 25 34 23 48 Q0 54 -22 48 C-25 34 -26 18 -26 0Z")

    static func drawSquat(_ root: GraphicsContext, p: Double, dark: Bool) {
        ChipDrawing.background(root, dark: dark, shadowX: 345, shadowRX: 110)
        let c = root.moved(10, 30)

        // Joint angles from upright, in degrees, and the joint positions they give
        // (ankle fixed at 330, 440; shin 95, thigh 100, hip to shoulder 118).
        let r = Double.pi / 180
        let shinAngle = 2 + 26 * p, thighAngle = 2 + 76 * p, lean = 2 + 33 * p
        let kneeX = 330 + 95 * sin(shinAngle * r), kneeY = 440 - 95 * cos(shinAngle * r)
        let hipX = kneeX - 100 * sin(thighAngle * r), hipY = kneeY - 100 * cos(thighAngle * r)
        let shoulderX = hipX + 118 * sin(lean * r), shoulderY = hipY - 118 * cos(lean * r)

        // Far leg: its own hip, with the knee found by two-bone IK so the ankle stays planted.
        let farHipX = hipX - 8, farHipY = hipY + 2
        let dx = 330 - farHipX, dy = 440 - farHipY
        let reach = min(194.9, (dx * dx + dy * dy).squareRoot())
        let farThigh = atan2(dx, dy) + acos(min(1, max(-1, (10000 + reach * reach - 9025) / (200 * reach))))
        let farKneeX = farHipX + 100 * sin(farThigh), farKneeY = farHipY + 100 * cos(farThigh)
        let farShin = atan2(farKneeX - 330, 440 - farKneeY) / r

        // Back to front: far arm and dumbbell, far leg, head and torso, near leg, waist, near arm.
        drawArm(c.moved(shoulderX + 13, shoulderY - 4), far: true)
        drawLeg(c.moved(10, -2), knee: (farKneeX, farKneeY), shin: farShin,
                hip: (farHipX, farHipY), thigh: farThigh / r, colors: .far, p: p)

        let torsoContext = c.moved(hipX, hipY, rotated: lean)
        drawHead(torsoContext.moved(3, -133, rotated: -lean * 0.75))
        torsoContext.fill(torso, Ink.skin)
        torsoContext.line(torsoLines, Ink.skinShade, width: 2)
        torsoContext.fill(chestHair, Ink.hair, opacity: 0.3)
        torsoContext.line(chestCurls, Ink.hair, width: 1.5, opacity: 0.75)
        torsoContext.fill(shortsTop, Ink.shorts)

        drawLeg(c, knee: (kneeX, kneeY), shin: shinAngle, hip: (hipX, hipY), thigh: thighAngle, colors: .near, p: p)

        // The waistband stretches a little as the hips fold.
        let waist = c.moved(hipX, hipY, rotated: lean)
        waist.fill(waistSkin, Ink.skin)
        let bottom = -12 - 9 * p
        var band = Path()
        band.move(to: CGPoint(x: -22, y: -25))
        band.addQuadCurve(to: CGPoint(x: 22, y: -25), control: CGPoint(x: 0, y: -20))
        band.addQuadCurve(to: CGPoint(x: 24, y: bottom), control: CGPoint(x: 24, y: bottom - 4))
        band.addQuadCurve(to: CGPoint(x: -26, y: -12), control: CGPoint(x: 0, y: -7 - 3 * p))
        band.addQuadCurve(to: CGPoint(x: -22, y: -25), control: CGPoint(x: -25, y: -19))
        band.closeSubpath()
        waist.fill(band, Ink.shortsDark)

        drawArm(c.moved(shoulderX, shoulderY), far: false)
    }

    private static func drawHead(_ c: GraphicsContext) {
        c.fill(neck, Ink.skin)
        c.fill(neckShade, Ink.skinShade)
        c.fill(face, Ink.skin)
        c.fill(hairFade, Ink.hairFade)
        c.fill(hair, Ink.hair)
        c.line(hairTexture, Ink.hairTexture, width: 1.8)
        c.fill(ear, Ink.ear)
        c.fill(eye, Ink.eye)
        c.line(brow, Ink.hair, width: 2.5)
        c.line(mouth, Ink.mouth, width: 2)
        c.fill(moustache, Ink.hair)
    }

    private static func drawLeg(_ c: GraphicsContext, knee: (Double, Double), shin shinAngle: Double,
                                hip: (Double, Double), thigh thighAngle: Double, colors: LegColors, p: Double) {
        let shinContext = c.moved(knee.0, knee.1, rotated: shinAngle)
        shinContext.fill(shin, colors.skin)
        shinContext.fill(sock, colors.sock)
        c.fill(boot, colors.boot)
        c.fill(sole, colors.sole)

        let thighContext = c.moved(hip.0, hip.1, rotated: -thighAngle)
        thighContext.fill(thigh, colors.skin)
        if colors.showsGlow {
            thighContext.fill(quads, Ink.glow, opacity: 0.3 + 0.7 * p)
        }
        thighContext.fill(legShorts, colors.shorts)
    }

    private static func drawArm(_ c: GraphicsContext, far: Bool) {
        c.fill(arm, far ? Ink.skinShade : Ink.armSkin)
        if !far { c.line(armLine, Ink.skinShade, width: 2) }
        c.fill(bar, far ? 0x6F7D82 : Ink.bar)
        c.fill(plates, far ? 0x16232A : Ink.plate)
        c.fill(hand, far ? Ink.skinShade : Ink.skin)
        if !far { c.line(fingers, Ink.skinShade, width: 1.5) }
    }
}
