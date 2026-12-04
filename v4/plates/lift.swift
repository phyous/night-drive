import Vision
import AppKit
import CoreImage
let args = CommandLine.arguments
let url = URL(fileURLWithPath: args[1])
let req = VNGenerateForegroundInstanceMaskRequest()
let h = VNImageRequestHandler(url: url)
try h.perform([req])
guard let r = req.results?.first else { print("no subject"); exit(1) }
let buf = try r.generateScaledMaskForImage(forInstances: r.allInstances, from: h)
let ci = CIImage(cvPixelBuffer: buf)
let rep = NSBitmapImageRep(ciImage: ci)
try rep.representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: args[2]))
print("ok", r.allInstances.count)
