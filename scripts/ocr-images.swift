// Prints the text found in each image (Apple Vision, macOS only), one block per file starting with "## <path>".
// Used by scrub-check.sh so screenshots are checked against the same patterns and denylist as text files.
//   swift scripts/ocr-images.swift a.png b.jpg
import Foundation
import Vision
import AppKit

for path in CommandLine.arguments.dropFirst() {
  guard let img = NSImage(contentsOfFile: path), let cg = img.cgImage(forProposedRect: nil, context: nil, hints: nil) else { print("## \(path)\n(unreadable)"); continue }
  let req = VNRecognizeTextRequest()
  req.recognitionLevel = .accurate
  req.usesLanguageCorrection = false
  req.minimumTextHeight = 0.004
  try? VNImageRequestHandler(cgImage: cg, options: [:]).perform([req])
  print("## \(path)")
  for o in req.results ?? [] { if let t = o.topCandidates(1).first { print(t.string) } }
}
