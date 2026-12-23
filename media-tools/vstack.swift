import CoreGraphics
import ImageIO
import UniformTypeIdentifiers
import Foundation
let a = CommandLine.arguments; let out = a[1]
let imgs = a.dropFirst(2).compactMap { p -> CGImage? in
  guard let s = CGImageSourceCreateWithURL(URL(fileURLWithPath: p) as CFURL, nil) else { return nil }
  return CGImageSourceCreateImageAtIndex(s, 0, nil) }
let w = imgs.map { $0.width }.max()!, gap = 8
let h = imgs.reduce(0) { $0 + $1.height } + gap * (imgs.count - 1)
let ctx = CGContext(data: nil, width: w, height: h, bitsPerComponent: 8, bytesPerRow: 0, space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGImageAlphaInfo.noneSkipLast.rawValue)!
ctx.setFillColor(CGColor(red: 1, green: 0.84, blue: 0, alpha: 1)); ctx.fill(CGRect(x: 0, y: 0, width: w, height: h))
var y = h
for im in imgs { y -= im.height; ctx.draw(im, in: CGRect(x: 0, y: y, width: im.width, height: im.height)); y -= gap }
let d = CGImageDestinationCreateWithURL(URL(fileURLWithPath: out) as CFURL, UTType.jpeg.identifier as CFString, 1, nil)!
CGImageDestinationAddImage(d, ctx.makeImage()!, [kCGImageDestinationLossyCompressionQuality: 0.75] as CFDictionary); CGImageDestinationFinalize(d)
print("stacked \(imgs.count) -> \(w)x\(h)")
