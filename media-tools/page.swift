import PDFKit
import CoreGraphics
import ImageIO
import UniformTypeIdentifiers
import Foundation
// page.swift <pdf> <pageIndex0> <scale> <out.png> [cropX cropY cropW cropH in page points, origin top-left] [rotate90]
let a = CommandLine.arguments
let doc = PDFDocument(url: URL(fileURLWithPath: a[1]))!; let page = doc.page(at: Int(a[2])!)!
let s = Double(a[3])!; let r = page.bounds(for: .mediaBox)
let W = Int(r.width*s), H = Int(r.height*s)
let ctx = CGContext(data: nil, width: W, height: H, bitsPerComponent: 8, bytesPerRow: 0, space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGImageAlphaInfo.noneSkipLast.rawValue)!
ctx.setFillColor(CGColor(red: 1, green: 1, blue: 1, alpha: 1)); ctx.fill(CGRect(x: 0, y: 0, width: W, height: H))
ctx.scaleBy(x: s, y: s); ctx.translateBy(x: -r.minX, y: -r.minY); page.draw(with: .mediaBox, to: ctx)
var img = ctx.makeImage()!
if a.count > 8 {
  let c = CGRect(x: Double(a[5])!*s, y: Double(a[6])!*s, width: Double(a[7])!*s, height: Double(a[8])!*s)
  img = img.cropping(to: c)!
}
if a.count > 9 && a[9] == "rot" {   // rotate 90deg clockwise -> portrait
  let w = img.width, h = img.height
  let rc = CGContext(data: nil, width: h, height: w, bitsPerComponent: 8, bytesPerRow: 0, space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGImageAlphaInfo.noneSkipLast.rawValue)!
  rc.translateBy(x: 0, y: CGFloat(w)); rc.rotate(by: -.pi/2)
  rc.draw(img, in: CGRect(x: 0, y: 0, width: w, height: h)); img = rc.makeImage()!
}
let d = CGImageDestinationCreateWithURL(URL(fileURLWithPath: a[4]) as CFURL, UTType.png.identifier as CFString, 1, nil)!
CGImageDestinationAddImage(d, img, nil); CGImageDestinationFinalize(d); print("wrote \(img.width)x\(img.height)")
