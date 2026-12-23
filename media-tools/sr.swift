import AVFoundation
import CoreImage
import VideoToolbox
import ImageIO
import UniformTypeIdentifiers

// sr.swift <src.mp4> <outDesktop.mp4> <outMobile.mp4> <poster.jpg> [kbpsDesktop kbpsMobile widthDesktop widthMobile]
// Apple ML super-resolution (VTSuperResolutionScaler, macOS 26, 4x, video mode with temporal reference).
// Video mode takes landscape frames up to 1920x1080, so a portrait 720x1280 source is rotated to
// 1280x720, upscaled to 5120x2880, rotated back and Lanczos-downscaled to 1080x1920 and 720x1280.
// Both outputs: every frame a keyframe (for scroll scrubbing).

let a = CommandLine.arguments
let src = a[1], outD = a[2], outM = a[3], posterPath = a[4]
let kD = a.count > 5 ? Int(a[5])! : 11000, kM = a.count > 6 ? Int(a[6])! : 5200
let wDk = a.count > 7 ? Int(a[7])! : 1080, wMb = a.count > 8 ? Int(a[8])! : 720
let hDk = wDk * 16 / 9, hMb = wMb * 16 / 9

let asset = AVURLAsset(url: URL(fileURLWithPath: src))
let track = try await asset.loadTracks(withMediaType: .video).first!
let nat = try await track.load(.naturalSize)
let fps = try await track.load(.nominalFrameRate)
let inW = Int(nat.height), inH = Int(nat.width)          // after rotating portrait -> landscape
guard let cfg = VTSuperResolutionScalerConfiguration(frameWidth: inW, frameHeight: inH, scaleFactor: 4, inputType: .video,
  usePrecomputedFlow: false, qualityPrioritization: .normal, revision: VTSuperResolutionScalerConfiguration.defaultRevision)
else { print("config failed"); exit(1) }
if cfg.configurationModelStatus != .ready { print("model not ready:", cfg.configurationModelStatus.rawValue); exit(1) }
let proc = VTFrameProcessor()
try proc.startSession(configuration: cfg)

func pool(_ attrs: [String: Any]) -> CVPixelBufferPool {
  var p: CVPixelBufferPool?; CVPixelBufferPoolCreate(nil, nil, attrs as CFDictionary, &p); return p!
}
let srcPool = pool(cfg.sourcePixelBufferAttributes), dstPool = pool(cfg.destinationPixelBufferAttributes)
func buf(_ p: CVPixelBufferPool) -> CVPixelBuffer { var b: CVPixelBuffer?; CVPixelBufferPoolCreatePixelBuffer(nil, p, &b); return b! }

let ctx = CIContext(options: [.workingColorSpace: CGColorSpace(name: CGColorSpace.sRGB)!])

let reader = try AVAssetReader(asset: asset)
let ro = AVAssetReaderTrackOutput(track: track, outputSettings: [kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_32BGRA])
ro.alwaysCopiesSampleData = false; reader.add(ro); reader.startReading()

func makeWriter(_ path: String, _ w: Int, _ h: Int, _ kbps: Int) throws -> (AVAssetWriter, AVAssetWriterInput, AVAssetWriterInputPixelBufferAdaptor) {
  try? FileManager.default.removeItem(atPath: path)
  let wr = try AVAssetWriter(outputURL: URL(fileURLWithPath: path), fileType: .mp4); wr.shouldOptimizeForNetworkUse = true
  let inp = AVAssetWriterInput(mediaType: .video, outputSettings: [AVVideoCodecKey: AVVideoCodecType.h264, AVVideoWidthKey: w, AVVideoHeightKey: h,
    AVVideoCompressionPropertiesKey: [AVVideoAverageBitRateKey: kbps * 1000, AVVideoMaxKeyFrameIntervalKey: 1,
      AVVideoAllowFrameReorderingKey: false, AVVideoProfileLevelKey: AVVideoProfileLevelH264HighAutoLevel]])
  inp.expectsMediaDataInRealTime = false; wr.add(inp)
  let ad = AVAssetWriterInputPixelBufferAdaptor(assetWriterInput: inp, sourcePixelBufferAttributes: [
    kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_32BGRA, kCVPixelBufferWidthKey as String: w, kCVPixelBufferHeightKey as String: h])
  wr.startWriting(); wr.startSession(atSourceTime: .zero)
  return (wr, inp, ad)
}
let (wD, iD, aD) = try makeWriter(outD, wDk, hDk, kD)
let (wM, iM, aM) = try makeWriter(outM, wMb, hMb, kM)

func emit(_ img: CIImage, _ ad: AVAssetWriterInputPixelBufferAdaptor, _ inp: AVAssetWriterInput, _ t: CMTime) {
  var ob: CVPixelBuffer?; CVPixelBufferPoolCreatePixelBuffer(nil, ad.pixelBufferPool!, &ob)
  ctx.render(img, to: ob!)
  while !inp.isReadyForMoreMediaData { usleep(2000) }
  ad.append(ob!, withPresentationTime: t)
}

var prevSrc: VTFrameProcessorFrame?, prevOut: VTFrameProcessorFrame?
var n = 0
let frameDur = CMTime(value: 1, timescale: CMTimeScale(max(1, Int32(fps.rounded()))))
while let sb = ro.copyNextSampleBuffer(), let pb = CMSampleBufferGetImageBuffer(sb) {
  let pts = CMTimeMultiply(frameDur, multiplier: Int32(n))
  // portrait -> landscape
  let rot = CIImage(cvPixelBuffer: pb).oriented(.right)
  let s = buf(srcPool); ctx.render(rot.transformed(by: CGAffineTransform(translationX: -rot.extent.minX, y: -rot.extent.minY)), to: s)
  let d = buf(dstPool)
  let sf = VTFrameProcessorFrame(buffer: s, presentationTimeStamp: pts)!
  let df = VTFrameProcessorFrame(buffer: d, presentationTimeStamp: pts)!
  let params = VTSuperResolutionScalerParameters(sourceFrame: sf, previousFrame: prevSrc, previousOutputFrame: prevOut,
    opticalFlow: nil, submissionMode: .sequential, destinationFrame: df)!
  let sem = DispatchSemaphore(value: 0); var perr: Error?
  proc.process(parameters: params) { _, e in perr = e; sem.signal() }
  sem.wait()
  if let perr { print("process error at frame \(n):", perr); exit(2) }
  prevSrc = sf; prevOut = df
  if n == 0, let dbg = ProcessInfo.processInfo.environment["SR_DEBUG"] {
    for (name, b) in [("src", s), ("dst", d)] {
      let im = CIImage(cvPixelBuffer: b); let cg = ctx.createCGImage(im, from: im.extent)!
      let o = CGImageDestinationCreateWithURL(URL(fileURLWithPath: dbg + "-" + name + ".jpg") as CFURL, UTType.jpeg.identifier as CFString, 1, nil)!
      CGImageDestinationAddImage(o, cg, nil); CGImageDestinationFinalize(o)
      let st = CIImage(cvPixelBuffer: b).applyingFilter("CIAreaAverage", parameters: [kCIInputExtentKey: CIVector(cgRect: im.extent)])
      var px = [Float](repeating: 0, count: 4); ctx.render(st, toBitmap: &px, rowBytes: 16, bounds: CGRect(x: 0, y: 0, width: 1, height: 1), format: .RGBAf, colorSpace: nil)
      print(name, im.extent, "avg", px)
    }
    exit(0)
  }
  // back to portrait, then down to delivery sizes
  var up = CIImage(cvPixelBuffer: d).oriented(.left)
  up = up.transformed(by: CGAffineTransform(translationX: -up.extent.minX, y: -up.extent.minY))
  let big = up.extent.width
  let dImg = up.applyingFilter("CILanczosScaleTransform", parameters: [kCIInputScaleKey: Double(wDk) / big, kCIInputAspectRatioKey: 1.0])
  let mImg = up.applyingFilter("CILanczosScaleTransform", parameters: [kCIInputScaleKey: Double(wMb) / big, kCIInputAspectRatioKey: 1.0])
  emit(dImg.cropped(to: CGRect(x: 0, y: 0, width: wDk, height: hDk)), aD, iD, pts)
  emit(mImg.cropped(to: CGRect(x: 0, y: 0, width: wMb, height: hMb)), aM, iM, pts)
  if n == 0 {
    let cg = ctx.createCGImage(dImg, from: CGRect(x: 0, y: 0, width: wDk, height: hDk))!
    let dst = CGImageDestinationCreateWithURL(URL(fileURLWithPath: posterPath) as CFURL, UTType.jpeg.identifier as CFString, 1, nil)!
    CGImageDestinationAddImage(dst, cg, [kCGImageDestinationLossyCompressionQuality: 0.92] as CFDictionary); CGImageDestinationFinalize(dst)
  }
  n += 1
  if n % 50 == 0 { print("frame \(n)") }
}
proc.endSession()
iD.markAsFinished(); iM.markAsFinished()
await wD.finishWriting(); await wM.finishWriting()
for p in [outD, outM] { let b = (try FileManager.default.attributesOfItem(atPath: p)[.size] as! NSNumber).intValue; print("\(p.split(separator: "/").last!): \(n) frames, \(b / 1024) KB") }
