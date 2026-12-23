import PDFKit
import CoreGraphics
import ImageIO
import UniformTypeIdentifiers
import Foundation
// pdfrender.swift <file.pdf> <outDir> [scale=1.6]
// Renders every page to p01.jpg, p02.jpg ... and prints each page's text layer.
// (No poppler on this Mac, so PDFs are read with PDFKit.)
let a = CommandLine.arguments
let doc = PDFDocument(url: URL(fileURLWithPath: a[1]))!, out = a[2], s = a.count > 3 ? Double(a[3])! : 1.6
for i in 0..<doc.pageCount {
  let page = doc.page(at: i)!, r = page.bounds(for: .mediaBox)
  let W = Int(r.width * s), H = Int(r.height * s)
  let ctx = CGContext(data: nil, width: W, height: H, bitsPerComponent: 8, bytesPerRow: 0, space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGImageAlphaInfo.noneSkipLast.rawValue)!
  ctx.setFillColor(CGColor(red: 1, green: 1, blue: 1, alpha: 1)); ctx.fill(CGRect(x: 0, y: 0, width: W, height: H))
  ctx.scaleBy(x: s, y: s); ctx.translateBy(x: -r.minX, y: -r.minY); page.draw(with: .mediaBox, to: ctx)
  let d = CGImageDestinationCreateWithURL(URL(fileURLWithPath: "\(out)/p\(String(format: "%02d", i + 1)).jpg") as CFURL, UTType.jpeg.identifier as CFString, 1, nil)!
  CGImageDestinationAddImage(d, ctx.makeImage()!, [kCGImageDestinationLossyCompressionQuality: 0.75] as CFDictionary); CGImageDestinationFinalize(d)
  print("--- page \(i + 1) ---\n" + ((page.string ?? "").isEmpty ? "(no text layer)" : page.string!))
}
