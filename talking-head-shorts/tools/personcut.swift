// 把画面里的人抠出来（人以外透明），存成 PNG，大小和原图一样。用苹果 Vision 的人像分割，全在本机。
// 编：swiftc -O 抠人.swift -o bin/personcut    用：bin/personcut 输入.png 输出.png
import Foundation; import Vision; import CoreImage; import ImageIO; import UniformTypeIdentifiers
let a = CommandLine.arguments
guard a.count == 3, let src = CGImageSourceCreateWithURL(URL(fileURLWithPath: a[1]) as CFURL, nil),
      let img = CGImageSourceCreateImageAtIndex(src, 0, nil) else { print("用法：personcut 输入 输出"); exit(1) }
let req = VNGeneratePersonSegmentationRequest(); req.qualityLevel = .accurate; req.outputPixelFormat = kCVPixelFormatType_OneComponent8
try VNImageRequestHandler(cgImage: img).perform([req])
guard let m = req.results?.first?.pixelBuffer else { print("没找到人"); exit(2) }
let base = CIImage(cgImage: img); var mask = CIImage(cvPixelBuffer: m)
mask = mask.transformed(by: CGAffineTransform(scaleX: base.extent.width / mask.extent.width, y: base.extent.height / mask.extent.height))
let out = base.applyingFilter("CIBlendWithMask", parameters: [kCIInputBackgroundImageKey: CIImage.empty().cropped(to: base.extent), kCIInputMaskImageKey: mask])
let ctx = CIContext(); guard let cg = ctx.createCGImage(out, from: base.extent, format: .RGBA8, colorSpace: CGColorSpace(name: CGColorSpace.sRGB)),
  let dst = CGImageDestinationCreateWithURL(URL(fileURLWithPath: a[2]) as CFURL, UTType.png.identifier as CFString, 1, nil) else { exit(3) }
CGImageDestinationAddImage(dst, cg, nil); CGImageDestinationFinalize(dst); print("好了 \(cg.width)×\(cg.height)")
