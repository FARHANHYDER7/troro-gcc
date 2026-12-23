import AVFoundation
import CoreGraphics
import ImageIO
import UniformTypeIdentifiers
// sheet.swift <src> <out.jpg> <start> <end> <n> <perRow> [cellW]
let a = CommandLine.arguments
let asset = AVURLAsset(url: URL(fileURLWithPath: a[1]))
let tr = try await asset.loadTracks(withMediaType: .video).first!
let nat = try await tr.load(.naturalSize); let tf = try await tr.load(.preferredTransform)
let disp = CGRect(origin: .zero, size: nat).applying(tf)
let dw = abs(disp.width), dh = abs(disp.height)
let dur = try await asset.load(.duration).seconds
let fps = try await tr.load(.nominalFrameRate); let rate = try await tr.load(.estimatedDataRate)
let start = Double(a[3])!, end = min(Double(a[4])!, dur - 0.05), n = Int(a[5])!, per = Int(a[6])!
let cw = a.count > 7 ? Int(a[7])! : 180
let ch = Int(Double(cw) * dh / dw)
let gen = AVAssetImageGenerator(asset: asset); gen.appliesPreferredTrackTransform = true
gen.requestedTimeToleranceBefore = .zero; gen.requestedTimeToleranceAfter = .zero
gen.maximumSize = CGSize(width: cw, height: ch)
let rows = (n + per - 1) / per
let ctx = CGContext(data: nil, width: cw*per, height: ch*rows, bitsPerComponent: 8, bytesPerRow: 0, space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGImageAlphaInfo.noneSkipLast.rawValue)!
var ts: [String] = []
for i in 0..<n {
  let t = start + (end - start) * Double(i) / Double(max(1, n-1)); ts.append(String(format: "%.1f", t))
  if let (img, _) = try? await gen.image(at: CMTime(seconds: t, preferredTimescale: 600)) {
    ctx.draw(img, in: CGRect(x: (i%per)*cw, y: (rows-1-i/per)*ch, width: cw, height: ch))
  }
}
let d = CGImageDestinationCreateWithURL(URL(fileURLWithPath: a[2]) as CFURL, UTType.jpeg.identifier as CFString, 1, nil)!
CGImageDestinationAddImage(d, ctx.makeImage()!, [kCGImageDestinationLossyCompressionQuality: 0.78] as CFDictionary); CGImageDestinationFinalize(d)
print("\((a[1] as NSString).lastPathComponent): \(Int(dw))x\(Int(dh)) \(String(format:"%.1f",dur))s \(Int(fps.rounded()))fps \(Int(rate/1000))kbps")
print("  t: " + ts.joined(separator: " "))
