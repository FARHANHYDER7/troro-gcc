import AVFoundation
import CoreGraphics
import ImageIO
import UniformTypeIdentifiers
import Foundation
// sunvid.swift <src.png> <out.mp4> <poster.jpg>
// A slow push-in on the glass-roof car while a band of sunlight sweeps across it.
// The loop is seamless: the zoom returns to its start and the light enters and
// leaves outside the frame.
let a = CommandLine.arguments
let src = CGImageSourceCreateImageAtIndex(CGImageSourceCreateWithURL(URL(fileURLWithPath: a[1]) as CFURL, nil)!, 0, nil)!
let W = 600, H = 800, fps = 30, secs = 6.0, N = Int(secs * Double(fps))
try? FileManager.default.removeItem(atPath: a[2])
let w = try AVAssetWriter(outputURL: URL(fileURLWithPath: a[2]), fileType: .mp4); w.shouldOptimizeForNetworkUse = true
let input = AVAssetWriterInput(mediaType: .video, outputSettings: [AVVideoCodecKey: AVVideoCodecType.h264, AVVideoWidthKey: W, AVVideoHeightKey: H,
  AVVideoCompressionPropertiesKey: [AVVideoAverageBitRateKey: 1_150_000, AVVideoMaxKeyFrameIntervalKey: 30,
    AVVideoAllowFrameReorderingKey: false, AVVideoProfileLevelKey: AVVideoProfileLevelH264HighAutoLevel]])
input.expectsMediaDataInRealTime = false
let ad = AVAssetWriterInputPixelBufferAdaptor(assetWriterInput: input, sourcePixelBufferAttributes: [
  kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_32BGRA, kCVPixelBufferWidthKey as String: W, kCVPixelBufferHeightKey as String: H])
w.add(input); w.startWriting(); w.startSession(atSourceTime: .zero)
let cs = CGColorSpaceCreateDeviceRGB()
let warm = { (al: CGFloat) in CGColor(red: 1, green: 0.95, blue: 0.84, alpha: al) }
let band = CGGradient(colorsSpace: cs, colors: [warm(0), warm(0.34), warm(0)] as CFArray, locations: [0, 0.5, 1])!
let core = CGGradient(colorsSpace: cs, colors: [warm(0), warm(0.46), warm(0)] as CFArray, locations: [0, 0.5, 1])!
let trail = CGGradient(colorsSpace: cs, colors: [warm(0), warm(0.2), warm(0)] as CFArray, locations: [0, 0.5, 1])!
let vign = CGGradient(colorsSpace: cs, colors: [CGColor(gray: 0, alpha: 0), CGColor(gray: 0, alpha: 0.32)] as CFArray, locations: [0.55, 1])!
func ease(_ x: Double) -> Double { let t = max(0, min(1, x)); return t < 0.5 ? 4*t*t*t : 1 - pow(-2*t + 2, 3)/2 }
var poster: CGImage? = nil
for i in 0..<N {
  while !input.isReadyForMoreMediaData { usleep(1000) }
  var pb: CVPixelBuffer? = nil
  CVPixelBufferPoolCreatePixelBuffer(nil, ad.pixelBufferPool!, &pb)
  let buf = pb!; CVPixelBufferLockBaseAddress(buf, [])
  let ctx = CGContext(data: CVPixelBufferGetBaseAddress(buf), width: W, height: H, bitsPerComponent: 8,
    bytesPerRow: CVPixelBufferGetBytesPerRow(buf), space: cs,
    bitmapInfo: CGImageAlphaInfo.premultipliedFirst.rawValue | CGBitmapInfo.byteOrder32Little.rawValue)!
  let t = Double(i) / Double(N)
  ctx.setFillColor(CGColor(gray: 0, alpha: 1)); ctx.fill(CGRect(x: 0, y: 0, width: W, height: H))
  // cover-fit, then a gentle push-in toward the glass roof that returns to start
  let cover = max(Double(W) / Double(src.width), Double(H) / Double(src.height))
  let s = cover * (1.0 + 0.085 * (0.5 - 0.5 * cos(2 * .pi * t)))
  let dw = Double(src.width) * s, dh = Double(src.height) * s
  let px = 0.5, py = 0.55                               // pivot on the roof glass (CG y is bottom-up)
  let x = Double(W) * px - dw * px, y = Double(H) * py - dh * py
  ctx.interpolationQuality = .high
  ctx.draw(src, in: CGRect(x: x, y: y, width: dw, height: dh))
  // sunlight: a warm band crossing top-left to bottom-right, in view for the first ~70% of the loop
  let dx = Double(W), dy = -Double(H); let len = (dx*dx + dy*dy).squareRoot()
  let ux = dx / len, uy = dy / len
  // gentle sine ease across most of the loop, so the light is in frame most of the time
  let q = max(0, min(1, (t - 0.02) / 0.9)), m = -cos(.pi * q)          // -1 .. 1 along the diagonal
  let reach = 0.66 * len
  ctx.setBlendMode(.screen)
  for (g, hw, off) in [(band, 0.36 * Double(W), 0.0), (core, 0.06 * Double(W), 0.0), (trail, 0.10 * Double(W), -0.34)] {
    let mm = m + off
    let cx = Double(W)/2 + ux * reach * mm, cy = Double(H)/2 + uy * reach * mm
    ctx.drawLinearGradient(g, start: CGPoint(x: cx - ux*hw, y: cy - uy*hw), end: CGPoint(x: cx + ux*hw, y: cy + uy*hw), options: [])
  }
  ctx.setBlendMode(.normal)
  ctx.drawRadialGradient(vign, startCenter: CGPoint(x: W/2, y: H/2), startRadius: 0,
    endCenter: CGPoint(x: W/2, y: H/2), endRadius: CGFloat(Double(max(W, H)) * 0.72), options: [.drawsAfterEndLocation])
  if i == 0 { poster = ctx.makeImage() }
  CVPixelBufferUnlockBaseAddress(buf, [])
  ad.append(buf, withPresentationTime: CMTime(value: CMTimeValue(i), timescale: CMTimeScale(fps)))
}
input.markAsFinished(); await w.finishWriting()
if w.status != .completed { print("writer error", w.error as Any) }
let d = CGImageDestinationCreateWithURL(URL(fileURLWithPath: a[3]) as CFURL, UTType.jpeg.identifier as CFString, 1, nil)!
CGImageDestinationAddImage(d, poster!, [kCGImageDestinationLossyCompressionQuality: 0.8] as CFDictionary); CGImageDestinationFinalize(d)
let bytes = (try FileManager.default.attributesOfItem(atPath: a[2])[.size] as! NSNumber).intValue
print("sunroof video: \(N) frames, \(secs)s, \(W)x\(H), \(bytes/1024) KB")
