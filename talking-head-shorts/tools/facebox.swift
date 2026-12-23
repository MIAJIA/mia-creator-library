// 用苹果自带的 Vision 找每张图里的人脸和上半身，输出 JSON（像素坐标，左上角为原点）。
// 用法：swift 人脸.swift 图片1 图片2 ...   或   swift 人脸.swift @清单.txt
import Foundation
import Vision
import AppKit
var files = Array(CommandLine.arguments.dropFirst())
if files.count == 1 && files[0].hasPrefix("@") { files = try! String(contentsOfFile: String(files[0].dropFirst())).split(separator: "\n").map(String.init) }
var out: [[String: Any]] = []
for f in files {
  guard let img = NSImage(contentsOfFile: f), let cg = img.cgImage(forProposedRect: nil, context: nil, hints: nil) else { continue }
  let W = Double(cg.width), H = Double(cg.height)
  let face = VNDetectFaceRectanglesRequest()
  let body = VNDetectHumanRectanglesRequest(); body.upperBodyOnly = true
  try? VNImageRequestHandler(cgImage: cg, options: [:]).perform([face, body])
  func box(_ r: CGRect) -> [Int] { [Int(r.minX * W), Int((1 - r.maxY) * H), Int(r.width * W), Int(r.height * H)] }
  out.append(["f": f,
    "faces": (face.results ?? []).map { box($0.boundingBox) + [Int($0.confidence * 100)] },
    "bodies": (body.results ?? []).map { box($0.boundingBox) + [Int($0.confidence * 100)] }])
}
let d = try! JSONSerialization.data(withJSONObject: out)
FileManager.default.createFile(atPath: "/dev/stdout", contents: nil)
print(String(data: d, encoding: .utf8)!)
