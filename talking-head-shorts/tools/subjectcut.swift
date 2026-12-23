// 抠出图里的主体（物件、人），背景变透明，存成 PNG。用的是苹果 Vision 的「抠出主体」（macOS 14 起有）。
// 编：swiftc -O 抠图.swift -o bin/subjectcut    用：bin/subjectcut 输入.png 输出.png
// 程序名用英文：podcast-cover-from-footage 那边试过，程序名是中文时 Vision 不报错也不干活。
import Foundation; import Vision; import CoreImage; import ImageIO; import UniformTypeIdentifiers
let a = CommandLine.arguments
guard a.count == 3, let src = CGImageSourceCreateWithURL(URL(fileURLWithPath: a[1]) as CFURL, nil),
      let img = CGImageSourceCreateImageAtIndex(src, 0, nil) else { print("用法：subjectcut 输入 输出"); exit(1) }
let req = VNGenerateForegroundInstanceMaskRequest()
let h = VNImageRequestHandler(cgImage: img)
try h.perform([req])
guard let r = req.results?.first else { print("没找到主体"); exit(2) }
let buf = try r.generateMaskedImage(ofInstances: r.allInstances, from: h, croppedToInstancesExtent: true)
let ci = CIImage(cvPixelBuffer: buf); let ctx = CIContext()
guard let out = ctx.createCGImage(ci, from: ci.extent),
      let dst = CGImageDestinationCreateWithURL(URL(fileURLWithPath: a[2]) as CFURL, UTType.png.identifier as CFString, 1, nil) else { exit(3) }
CGImageDestinationAddImage(dst, out, nil); CGImageDestinationFinalize(dst)
print("\(r.allInstances.count) 个主体，\(out.width)×\(out.height)")
