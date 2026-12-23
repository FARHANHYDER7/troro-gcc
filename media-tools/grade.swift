import AVFoundation
import CoreImage
import CoreGraphics
import ImageIO
import UniformTypeIdentifiers

// grade.swift still <src.mp4> <t> <out.jpg>
// grade.swift video <src.mp4> <out.mp4> <kbps> <poster.jpg>
// Hue-selective: blue/cyan -> silver (desaturate, slight chrome lift). Reds and neutrals untouched.
func smooth(_ e0: Double, _ e1: Double, _ x: Double) -> Double {
  let t = max(0, min(1, (x - e0) / (e1 - e0))); return t * t * (3 - 2 * t)
}
func cube() -> (Data, Int) {
  let n = 64
  var d = [Float](repeating: 0, count: n*n*n*4)
  var i = 0
  for bz in 0..<n { for gy in 0..<n { for rx in 0..<n {
    let r = Double(rx)/Double(n-1), g = Double(gy)/Double(n-1), b = Double(bz)/Double(n-1)
    let mx = max(r,g,b), mn = min(r,g,b), c = mx - mn
    var h = 0.0
    if c > 1e-6 {
      if mx == r { h = 60 * ((g - b)/c).truncatingRemainder(dividingBy: 6) }
      else if mx == g { h = 60 * ((b - r)/c + 2) }
      else { h = 60 * ((r - g)/c + 4) }
      if h < 0 { h += 360 }
    }
    let s = mx > 0 ? c/mx : 0, v = mx
    // blue/cyan band centred ~205deg: full inside +-30, gone by +-52
    let dist = abs(h - 205)
    let hueW = 1 - smooth(38, 68, dist)
    // weight by chroma, not HSV saturation: HSV inflates saturation in dark pixels, and
    // desaturating dark navy exposes the source's compression blocks
    let chromaW = smooth(0.22, 0.46, c)
    let w = hueW * chromaW
    let s2 = s * (1 - 0.95 * w)
    let v2 = v                                // no lift: keep luma identical, so no new luma edges
    // back to RGB
    let c2 = v2 * s2, hp = h/60, x = c2 * (1 - abs(hp.truncatingRemainder(dividingBy: 2) - 1)), m = v2 - c2
    var (r1,g1,b1) = (0.0,0.0,0.0)
    switch hp { case 0..<1: (r1,g1,b1)=(c2,x,0); case 1..<2: (r1,g1,b1)=(x,c2,0); case 2..<3: (r1,g1,b1)=(0,c2,x)
      case 3..<4: (r1,g1,b1)=(0,x,c2); case 4..<5: (r1,g1,b1)=(x,0,c2); default: (r1,g1,b1)=(c2,0,x) }
    d[i]=Float(r1+m); d[i+1]=Float(g1+m); d[i+2]=Float(b1+m); d[i+3]=1; i += 4
  }}}
  return (d.withUnsafeBufferPointer { Data(buffer: $0) }, n)
}
let (cdata, cn) = cube()
func filter(_ img: CIImage) -> CIImage {
  let f = CIFilter(name: "CIColorCubeWithColorSpace")!
  f.setValue(cn, forKey: "inputCubeDimension"); f.setValue(cdata, forKey: "inputCubeData")
  f.setValue(CGColorSpace(name: CGColorSpace.sRGB)!, forKey: "inputColorSpace")
  f.setValue(img, forKey: kCIInputImageKey)
  return f.outputImage!.cropped(to: img.extent)
}
func writeJPG(_ cg: CGImage, _ path: String, _ q: Double = 0.84) {
  let d = CGImageDestinationCreateWithURL(URL(fileURLWithPath: path) as CFURL, UTType.jpeg.identifier as CFString, 1, nil)!
  CGImageDestinationAddImage(d, cg, [kCGImageDestinationLossyCompressionQuality: q] as CFDictionary); CGImageDestinationFinalize(d)
}
let a = CommandLine.arguments
let asset = AVURLAsset(url: URL(fileURLWithPath: a[2]))
let ctx = CIContext()

if a[1] == "still" {
  let gen = AVAssetImageGenerator(asset: asset); gen.appliesPreferredTrackTransform = true
  gen.requestedTimeToleranceBefore = .zero; gen.requestedTimeToleranceAfter = .zero
  let (img, _) = try await gen.image(at: CMTime(seconds: Double(a[3])!, preferredTimescale: 600))
  let ci = CIImage(cgImage: img)
  // side-by-side: before | after
  let after = ctx.createCGImage(filter(ci), from: ci.extent)!
  let w = img.width, h = img.height
  let out = CGContext(data: nil, width: w*2, height: h, bitsPerComponent: 8, bytesPerRow: 0, space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGImageAlphaInfo.noneSkipLast.rawValue)!
  out.draw(img, in: CGRect(x: 0, y: 0, width: w, height: h)); out.draw(after, in: CGRect(x: w, y: 0, width: w, height: h))
  writeJPG(out.makeImage()!, a[4]); print("wrote \(a[4])")
} else {
  let outPath = a[3], kbps = Int(a[4])!, posterPath = a[5]
  let tr = try await asset.loadTracks(withMediaType: .video).first!
  let size = try await tr.load(.naturalSize)
  let vc = try await AVMutableVideoComposition.videoComposition(with: asset, applyingCIFiltersWithHandler: { req in
    req.finish(with: filter(req.sourceImage.clampedToExtent()).cropped(to: req.sourceImage.extent), context: nil)
  })
  try? FileManager.default.removeItem(atPath: outPath)
  let reader = try AVAssetReader(asset: asset)
  let ro = AVAssetReaderVideoCompositionOutput(videoTracks: [tr], videoSettings: [kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_420YpCbCr8BiPlanarVideoRange])
  ro.videoComposition = vc; ro.alwaysCopiesSampleData = false; reader.add(ro)
  let writer = try AVAssetWriter(outputURL: URL(fileURLWithPath: outPath), fileType: .mp4)
  writer.shouldOptimizeForNetworkUse = true
  let win = AVAssetWriterInput(mediaType: .video, outputSettings: [
    AVVideoCodecKey: AVVideoCodecType.h264, AVVideoWidthKey: Int(size.width), AVVideoHeightKey: Int(size.height),
    AVVideoCompressionPropertiesKey: [AVVideoAverageBitRateKey: kbps*1000, AVVideoMaxKeyFrameIntervalKey: 1,
      AVVideoAllowFrameReorderingKey: false, AVVideoProfileLevelKey: AVVideoProfileLevelH264HighAutoLevel]])
  win.expectsMediaDataInRealTime = false; writer.add(win)
  reader.startReading(); writer.startWriting(); writer.startSession(atSourceTime: .zero)
  var n = 0
  while let sb = ro.copyNextSampleBuffer() { while !win.isReadyForMoreMediaData { usleep(2000) }; if !win.append(sb) { print("append failed", writer.error as Any); break }; n += 1 }
  win.markAsFinished(); await writer.finishWriting()
  if writer.status != .completed { print("writer error", writer.error as Any) }
  let g2 = AVAssetImageGenerator(asset: AVURLAsset(url: URL(fileURLWithPath: outPath))); g2.appliesPreferredTrackTransform = true
  g2.requestedTimeToleranceBefore = .zero; g2.requestedTimeToleranceAfter = .zero
  let (p, _) = try await g2.image(at: .zero); writeJPG(p, posterPath, 0.82)
  let bytes = (try FileManager.default.attributesOfItem(atPath: outPath)[.size] as! NSNumber).intValue
  print("graded \(n) frames -> \(bytes/1024) KB")
}
