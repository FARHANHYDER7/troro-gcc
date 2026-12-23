import CoreGraphics
import ImageIO
import UniformTypeIdentifiers
import Foundation
let a = CommandLine.arguments; let out = a[1], per = Int(a[2])!, cw = Int(a[3])!
let imgs = a.dropFirst(4).compactMap { p -> CGImage? in
  guard let s = CGImageSourceCreateWithURL(URL(fileURLWithPath: p) as CFURL, nil) else { return nil }; return CGImageSourceCreateImageAtIndex(s, 0, nil) }
let ch = Int(Double(cw) * Double(imgs[0].height) / Double(imgs[0].width)); let rows = (imgs.count + per - 1) / per; let g = 6
let ctx = CGContext(data: nil, width: per*cw + (per-1)*g, height: rows*ch + (rows-1)*g, bitsPerComponent: 8, bytesPerRow: 0, space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGImageAlphaInfo.noneSkipLast.rawValue)!
ctx.setFillColor(CGColor(red: 1, green: 0.84, blue: 0, alpha: 1)); ctx.fill(CGRect(x: 0, y: 0, width: ctx.width, height: ctx.height))
for (i, im) in imgs.enumerated() { let r = i / per, c = i % per
  ctx.draw(im, in: CGRect(x: c*(cw+g), y: ctx.height - (r+1)*ch - r*g, width: cw, height: ch)) }
let d = CGImageDestinationCreateWithURL(URL(fileURLWithPath: out) as CFURL, UTType.jpeg.identifier as CFString, 1, nil)!
CGImageDestinationAddImage(d, ctx.makeImage()!, [kCGImageDestinationLossyCompressionQuality: 0.8] as CFDictionary); CGImageDestinationFinalize(d)
print("grid \(imgs.count)")
