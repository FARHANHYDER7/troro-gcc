import CoreGraphics
import ImageIO
import UniformTypeIdentifiers
import Foundation
// icons.swift <outDir> — white TRORO emblem on the brand black, as PNGs:
// favicon-48.png, favicon-96.png (rounded), apple-touch-icon.png 180 (square; iOS rounds it),
// icon-192.png, icon-512.png (square, for the web manifest)
let out = CommandLine.arguments[1]
let pts: [(CGFloat, CGFloat)] = [(0,0),(37.9,11),(41.05,63.7),(44.1,79.4),(47.15,63.7),(50.3,11),(88.2,0),(78.3,35.05),(65.2,56.9),(72,19.5),(60.5,22.9),(56,64.3),(44.1,100),(32.2,64.3),(27.7,22.9),(16.2,19.5),(23,56.9),(9.9,35.05)]
func render(_ size: Int, rounded: Bool, emblemH: CGFloat, name: String) {
  let s = CGFloat(size)
  let ctx = CGContext(data: nil, width: size, height: size, bitsPerComponent: 8, bytesPerRow: 0, space: CGColorSpace(name: CGColorSpace.sRGB)!, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
  ctx.setFillColor(CGColor(srgbRed: 11/255, green: 11/255, blue: 14/255, alpha: 1))
  let r = CGRect(x: 0, y: 0, width: s, height: s)
  if rounded { ctx.addPath(CGPath(roundedRect: r, cornerWidth: s * 0.22, cornerHeight: s * 0.22, transform: nil)); ctx.fillPath() } else { ctx.fill(r) }
  let k = s * emblemH / 100 / 100, w = 88.2 * k, h = 100 * k
  let ox = (s - w) / 2, oy = (s - h) / 2 - s * 0.01
  let p = CGMutablePath()
  for (i, (x, y)) in pts.enumerated() {
    let q = CGPoint(x: ox + x * k, y: s - (oy + y * k))   // SVG y-down -> CG y-up
    if i == 0 { p.move(to: q) } else { p.addLine(to: q) }
  }
  p.closeSubpath()
  ctx.setFillColor(CGColor(srgbRed: 1, green: 1, blue: 1, alpha: 1)); ctx.addPath(p); ctx.fillPath()
  let d = CGImageDestinationCreateWithURL(URL(fileURLWithPath: out + "/" + name) as CFURL, UTType.png.identifier as CFString, 1, nil)!
  CGImageDestinationAddImage(d, ctx.makeImage()!, nil); CGImageDestinationFinalize(d)
  print("wrote \(name)")
}
render(48, rounded: true, emblemH: 62, name: "favicon-48.png")
render(96, rounded: true, emblemH: 62, name: "favicon-96.png")
render(180, rounded: false, emblemH: 56, name: "apple-touch-icon.png")
render(192, rounded: false, emblemH: 56, name: "icon-192.png")
render(512, rounded: false, emblemH: 56, name: "icon-512.png")
