import UIKit

// TEMPORARY measuring probe Never commit.
@MainActor
enum AdaptiveProbeNative {
    private static var last = ""
    private static var hinge = "n/a"

    private static func log(_ s: String) {
        FileHandle.standardError.write(Data((s + "\n").utf8))
    }

    static func attach(to vc: UIViewController) {
        if #available(iOS 27.1, *) {
            vc.view.addInteraction(UIHingeInteraction { _, update in
                if let h = update.hinge { hinge = "status=\(h.status.rawValue),angle=\(Int(h.angle * 180 / .pi))" } else { hinge = "nil" }
            })
        }
        Timer.scheduledTimer(withTimeInterval: 0.5, repeats: true) { _ in
            MainActor.assumeIsolated { snapshot(vc) }
        }
    }

    private static func snapshot(_ vc: UIViewController) {
        let v = vc.view!
        let t = v.traitCollection
        var line = "NATIVE_PROBE bounds=\(Int(v.bounds.width))x\(Int(v.bounds.height))"
        line += " screen=\(Int(v.window?.windowScene?.screen.bounds.width ?? 0))x\(Int(v.window?.windowScene?.screen.bounds.height ?? 0))"
        line += " scale=\(t.displayScale) hSize=\(t.horizontalSizeClass.rawValue) vSize=\(t.verticalSizeClass.rawValue) idiom=\(t.userInterfaceIdiom.rawValue)"
        if #available(iOS 16.0, *) { line += " orient=\(v.window?.windowScene?.effectiveGeometry.interfaceOrientation.rawValue ?? -1)" }
        let a = v.safeAreaInsets
        line += " safe=L\(Int(a.left)),T\(Int(a.top)),R\(Int(a.right)),B\(Int(a.bottom))"
        let m = v.layoutMargins
        line += " margins=L\(Int(m.left)),T\(Int(m.top)),R\(Int(m.right)),B\(Int(m.bottom))"
        if #available(iOS 27.1, *) {
            func fmt(_ regions: [UIView.ReservedRegion]) -> String {
                regions.map { r in "[\(Int(r.frame.minX)),\(Int(r.frame.minY)) \(Int(r.frame.width))x\(Int(r.frame.height)) active=\(r.isActive) m=\(r.margins)]" }.joined()
            }
            line += " division=" + fmt(v.reservedRegions(kind: .division, options: .includeInactive))
            line += " occlusion=" + fmt(v.reservedRegions(kind: .occlusion, options: .includeInactive))
            line += " hinge=\(hinge)"
        }
        if line != last { last = line; log(line) }
    }
}
