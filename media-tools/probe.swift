import AVFoundation
import CoreGraphics
import ImageIO
import UniformTypeIdentifiers
let a = CommandLine.arguments
let asset = AVURLAsset(url: URL(fileURLWithPath: a[1]))
let tr = try await asset.loadTracks(withMediaType: .video).first!
let size = try await tr.load(.naturalSize)
let dur = try await asset.load(.duration).seconds
let fps = try await tr.load(.nominalFrameRate)
let rate = try await tr.load(.estimatedDataRate)
let r = try AVAssetReader(asset: asset)
let o = AVAssetReaderTrackOutput(track: tr, outputSettings: nil); r.add(o); r.startReading()
var total = 0, sync = 0
while let sb = o.copyNextSampleBuffer() {
  total += 1
  let att = CMSampleBufferGetSampleAttachmentsArray(sb, createIfNecessary: false) as? [[CFString: Any]]
  if !((att?.first?[kCMSampleAttachmentKey_NotSync] as? Bool) ?? false) { sync += 1 }
}
print("\(Int(size.width))x\(Int(size.height)) \(String(format:"%.2f",dur))s \(fps)fps \(Int(rate/1000))kbps  frames=\(total) keyframes=\(sync)")
// contact sheet of N frames
if a.count > 2 {
  let n = Int(a[3]) ?? 8
  let gen = AVAssetImageGenerator(asset: asset); gen.appliesPreferredTrackTransform = true
  gen.requestedTimeToleranceBefore = .zero; gen.requestedTimeToleranceAfter = .zero
  gen.maximumSize = CGSize(width: 240, height: 426)
  let w = 240, h = 426
  let ctx = CGContext(data: nil, width: w*n, height: h, bitsPerComponent: 8, bytesPerRow: 0, space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGImageAlphaInfo.noneSkipLast.rawValue)!
  for i in 0..<n {
    let t = dur * (Double(i) + 0.5) / Double(n)
    if let (img, _) = try? await gen.image(at: CMTime(seconds: t, preferredTimescale: 600)) {
      ctx.draw(img, in: CGRect(x: i*w, y: 0, width: w, height: h))
    }
  }
  let d = CGImageDestinationCreateWithURL(URL(fileURLWithPath: a[2]) as CFURL, UTType.jpeg.identifier as CFString, 1, nil)!
  CGImageDestinationAddImage(d, ctx.makeImage()!, [kCGImageDestinationLossyCompressionQuality: 0.8] as CFDictionary)
  CGImageDestinationFinalize(d)
}
