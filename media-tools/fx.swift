import AVFoundation
import CoreImage
import ImageIO
import UniformTypeIdentifiers

// fx.swift enhance <src.mp4> <out.mp4> <outW> <outH> <kbps> <poster.jpg>
//   Lanczos upscale + light noise reduction + unsharp mask. Every frame a keyframe (for scrubbing).
// fx.swift mono <src.mp4> <out.mp4> <kbps> <poster.jpg>
//   Black and white (luma only, slight contrast). Keyframe every 30.
// fx.swift monoimg <in.jpg> <out.jpg>
//   Black-and-white still (posters, LQIP placeholders).

func mono(_ img: CIImage) -> CIImage {
  img.applyingFilter("CIColorControls", parameters: [kCIInputSaturationKey: 0, kCIInputContrastKey: 1.06])
}
func writeJPG(_ cg: CGImage, _ path: String, _ q: Double = 0.84) {
  let d = CGImageDestinationCreateWithURL(URL(fileURLWithPath: path) as CFURL, UTType.jpeg.identifier as CFString, 1, nil)!
  CGImageDestinationAddImage(d, cg, [kCGImageDestinationLossyCompressionQuality: q] as CFDictionary); CGImageDestinationFinalize(d)
}
let a = CommandLine.arguments
let ctx = CIContext()

if a[1] == "monoimg" {
  let src = CIImage(contentsOf: URL(fileURLWithPath: a[2]))!
  writeJPG(ctx.createCGImage(mono(src), from: src.extent)!, a[3]); print("wrote \(a[3])"); exit(0)
}

let enhance = a[1] == "enhance"
let asset = AVURLAsset(url: URL(fileURLWithPath: a[2]))
let outPath = a[3]
let tr = try await asset.loadTracks(withMediaType: .video).first!
let src = try await tr.load(.naturalSize)
let outW = enhance ? Int(a[4])! : Int(src.width), outH = enhance ? Int(a[5])! : Int(src.height)
let kbps = Int(enhance ? a[6] : a[4])!, posterPath = enhance ? a[7] : a[5]
let sx = Double(outW) / Double(src.width)

let vc = try await AVMutableVideoComposition.videoComposition(with: asset, applyingCIFiltersWithHandler: { req in
  let s = req.sourceImage
  var img: CIImage
  if enhance {
    img = s.clampedToExtent()
      .applyingFilter("CINoiseReduction", parameters: ["inputNoiseLevel": 0.012, "inputSharpness": 0.35])
      .cropped(to: s.extent)
      .applyingFilter("CILanczosScaleTransform", parameters: [kCIInputScaleKey: sx, kCIInputAspectRatioKey: 1.0])
    let ext = CGRect(x: 0, y: 0, width: outW, height: outH)
    img = img.clampedToExtent()
      .applyingFilter("CIUnsharpMask", parameters: [kCIInputRadiusKey: 2.2, kCIInputIntensityKey: 0.55])
      .cropped(to: ext)
  } else {
    img = mono(s.clampedToExtent()).cropped(to: s.extent)
  }
  req.finish(with: img, context: nil)
})
vc.renderSize = CGSize(width: outW, height: outH)

try? FileManager.default.removeItem(atPath: outPath)
let reader = try AVAssetReader(asset: asset)
let ro = AVAssetReaderVideoCompositionOutput(videoTracks: [tr], videoSettings: [kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_420YpCbCr8BiPlanarVideoRange])
ro.videoComposition = vc; ro.alwaysCopiesSampleData = false; reader.add(ro)
let writer = try AVAssetWriter(outputURL: URL(fileURLWithPath: outPath), fileType: .mp4)
writer.shouldOptimizeForNetworkUse = true
let win = AVAssetWriterInput(mediaType: .video, outputSettings: [
  AVVideoCodecKey: AVVideoCodecType.h264, AVVideoWidthKey: outW, AVVideoHeightKey: outH,
  AVVideoCompressionPropertiesKey: [AVVideoAverageBitRateKey: kbps * 1000, AVVideoMaxKeyFrameIntervalKey: enhance ? 1 : 30,
    AVVideoAllowFrameReorderingKey: false, AVVideoProfileLevelKey: AVVideoProfileLevelH264HighAutoLevel]])
win.expectsMediaDataInRealTime = false; writer.add(win)
reader.startReading(); writer.startWriting(); writer.startSession(atSourceTime: .zero)
var n = 0
while let sb = ro.copyNextSampleBuffer() { while !win.isReadyForMoreMediaData { usleep(2000) }; if !win.append(sb) { print("append failed", writer.error as Any); break }; n += 1 }
win.markAsFinished(); await writer.finishWriting()
if writer.status != .completed { print("writer error", writer.error as Any) }
let g2 = AVAssetImageGenerator(asset: AVURLAsset(url: URL(fileURLWithPath: outPath))); g2.appliesPreferredTrackTransform = true
g2.requestedTimeToleranceBefore = .zero; g2.requestedTimeToleranceAfter = .zero
let (p, _) = try await g2.image(at: .zero); writeJPG(p, posterPath, 0.86)
let bytes = (try FileManager.default.attributesOfItem(atPath: outPath)[.size] as! NSNumber).intValue
print("\(a[1]) \(n) frames \(outW)x\(outH) -> \(bytes/1024) KB")
