import AVFoundation
import CoreGraphics
import ImageIO
import UniformTypeIdentifiers
// enc.swift out poster keyInt kbps outW outH crop("x,y,w,h" display px | "cover") src seg(start-end)...
let a = CommandLine.arguments
let outPath = a[1], posterPath = a[2], keyInt = Int(a[3])!, kbps = Int(a[4])!
let outW = Int(a[5])!, outH = Int(a[6])!, cropSpec = a[7], src = a[8]
let segs: [(Double, Double)] = a.dropFirst(9).map { s in let p = s.split(separator: "-").map { Double($0)! }; return (p[0], p[1]) }
let asset = AVURLAsset(url: URL(fileURLWithPath: src))
let st = try await asset.loadTracks(withMediaType: .video).first!
let nat = try await st.load(.naturalSize); let tf = try await st.load(.preferredTransform)
let disp = CGRect(origin: .zero, size: nat).applying(tf); let dw = abs(disp.width), dh = abs(disp.height)
let comp = AVMutableComposition()
let ct = comp.addMutableTrack(withMediaType: .video, preferredTrackID: kCMPersistentTrackID_Invalid)!
var cursor = CMTime.zero
for (s, e) in segs {
  let r = CMTimeRange(start: CMTime(seconds: s, preferredTimescale: 600), end: CMTime(seconds: e, preferredTimescale: 600))
  try ct.insertTimeRange(r, of: st, at: cursor); cursor = cursor + r.duration
}
var cx = 0.0, cy = 0.0, cw = dw, ch = dh
if cropSpec != "cover" { let p = cropSpec.split(separator: ",").map { Double($0)! }; cx = p[0]; cy = p[1]; cw = p[2]; ch = p[3] }
else { let tar = Double(outW)/Double(outH), sar = dw/dh
  if sar > tar { cw = dh*tar; cx = (dw-cw)/2 } else { ch = dw/tar; cy = (dh-ch)/2 } }
let scale = Double(outW) / cw
var t = tf
t = t.concatenating(CGAffineTransform(translationX: -disp.minX, y: -disp.minY))
t = t.concatenating(CGAffineTransform(translationX: -cx, y: -cy))
t = t.concatenating(CGAffineTransform(scaleX: scale, y: scale))
let inst = AVMutableVideoCompositionInstruction(); inst.timeRange = CMTimeRange(start: .zero, duration: cursor)
let li = AVMutableVideoCompositionLayerInstruction(assetTrack: ct); li.setTransform(t, at: .zero); inst.layerInstructions = [li]
let vc = AVMutableVideoComposition(); vc.instructions = [inst]; vc.frameDuration = CMTime(value: 1, timescale: 30)
vc.renderSize = CGSize(width: outW, height: outH)
try? FileManager.default.removeItem(atPath: outPath)
let reader = try AVAssetReader(asset: comp)
let ro = AVAssetReaderVideoCompositionOutput(videoTracks: [ct], videoSettings: [kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_420YpCbCr8BiPlanarVideoRange])
ro.videoComposition = vc; ro.alwaysCopiesSampleData = false; reader.add(ro)
let w = try AVAssetWriter(outputURL: URL(fileURLWithPath: outPath), fileType: .mp4); w.shouldOptimizeForNetworkUse = true
let win = AVAssetWriterInput(mediaType: .video, outputSettings: [AVVideoCodecKey: AVVideoCodecType.h264, AVVideoWidthKey: outW, AVVideoHeightKey: outH,
  AVVideoCompressionPropertiesKey: [AVVideoAverageBitRateKey: kbps*1000, AVVideoMaxKeyFrameIntervalKey: keyInt,
    AVVideoAllowFrameReorderingKey: false, AVVideoProfileLevelKey: AVVideoProfileLevelH264HighAutoLevel, AVVideoExpectedSourceFrameRateKey: 30]])
win.expectsMediaDataInRealTime = false; w.add(win)
reader.startReading(); w.startWriting(); w.startSession(atSourceTime: .zero)
var n = 0
while let sb = ro.copyNextSampleBuffer() { while !win.isReadyForMoreMediaData { usleep(2000) }; if !win.append(sb) { print("append failed", w.error as Any); break }; n += 1 }
win.markAsFinished(); await w.finishWriting()
if w.status != .completed { print("writer error", w.error as Any) }
let g = AVAssetImageGenerator(asset: AVURLAsset(url: URL(fileURLWithPath: outPath))); g.appliesPreferredTrackTransform = true
g.requestedTimeToleranceBefore = .zero; g.requestedTimeToleranceAfter = .zero
let (img, _) = try await g.image(at: CMTime(seconds: Double(ProcessInfo.processInfo.environment["POSTER_T"] ?? "0.15")!, preferredTimescale: 600))
let d = CGImageDestinationCreateWithURL(URL(fileURLWithPath: posterPath) as CFURL, UTType.jpeg.identifier as CFString, 1, nil)!
CGImageDestinationAddImage(d, img, [kCGImageDestinationLossyCompressionQuality: 0.74] as CFDictionary); CGImageDestinationFinalize(d)
let bytes = (try FileManager.default.attributesOfItem(atPath: outPath)[.size] as! NSNumber).intValue
print("\((outPath as NSString).lastPathComponent): \(n)f \(String(format: "%.1f", cursor.seconds))s \(outW)x\(outH) \(bytes/1024)KB")
