import Foundation
import ImageIO
import UniformTypeIdentifiers
// webp.swift <in.jpg> <out.webp> [quality 0-1]
let a = CommandLine.arguments
let ids = CGImageDestinationCopyTypeIdentifiers() as! [String]
guard ids.contains("org.webmproject.webp") else { print("webp encode unsupported"); exit(3) }
let src = CGImageSourceCreateWithURL(URL(fileURLWithPath: a[1]) as CFURL, nil)!
let img = CGImageSourceCreateImageAtIndex(src, 0, nil)!
let d = CGImageDestinationCreateWithURL(URL(fileURLWithPath: a[2]) as CFURL, "org.webmproject.webp" as CFString, 1, nil)!
CGImageDestinationAddImage(d, img, [kCGImageDestinationLossyCompressionQuality: a.count > 3 ? Double(a[3])! : 0.8] as CFDictionary)
print(CGImageDestinationFinalize(d) ? "ok" : "failed")
