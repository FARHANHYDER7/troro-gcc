import AVFoundation
import ImageIO
import UniformTypeIdentifiers
// frame.swift <src.mp4> <t> <out.jpg> [quality]  — one full-resolution frame
let a = CommandLine.arguments
let gen = AVAssetImageGenerator(asset: AVURLAsset(url: URL(fileURLWithPath: a[1]))); gen.appliesPreferredTrackTransform = true
gen.requestedTimeToleranceBefore = .zero; gen.requestedTimeToleranceAfter = .zero
let (img, _) = try await gen.image(at: CMTime(seconds: Double(a[2])!, preferredTimescale: 600))
let d = CGImageDestinationCreateWithURL(URL(fileURLWithPath: a[3]) as CFURL, UTType.jpeg.identifier as CFString, 1, nil)!
CGImageDestinationAddImage(d, img, [kCGImageDestinationLossyCompressionQuality: a.count > 4 ? Double(a[4])! : 0.9] as CFDictionary); CGImageDestinationFinalize(d)
print("\(img.width)x\(img.height) -> \(a[3])")
