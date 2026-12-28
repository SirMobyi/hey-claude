// Small helper for assistant.py.
//   soundctl playing BUNDLE_ID   prints 1 if that app is making sound on this Mac, else 0
//   soundctl output              prints the ID of the Mac's current sound output
//   soundctl output NAME_OR_ID   switches the Mac's sound output (an ID, or the start of a name), but not its alerts
//   soundctl on NAME             prints 1 if the Mac's sound already goes to the output whose name starts with NAME
//   soundctl speaker NAME        prints "gone", "connected" or "output" (connected, and the Mac's sound goes there), then
//                                the ID of the Mac's current sound output
//   soundctl builtin             prints the ID of the Mac's own speakers
//   soundctl alerts              prints the ID of the output that alert sounds use
import CoreAudio
import Foundation

let system = AudioObjectID(kAudioObjectSystemObject)

func address(_ s: AudioObjectPropertySelector, _ scope: AudioObjectPropertyScope = kAudioObjectPropertyScopeGlobal) -> AudioObjectPropertyAddress {
    AudioObjectPropertyAddress(mSelector: s, mScope: scope, mElement: kAudioObjectPropertyElementMain)
}
func number(_ o: AudioObjectID, _ s: AudioObjectPropertySelector) -> UInt32 {
    var a = address(s), v: UInt32 = 0, n = UInt32(4)
    return AudioObjectGetPropertyData(o, &a, 0, nil, &n, &v) == noErr ? v : 0
}
func text(_ o: AudioObjectID, _ s: AudioObjectPropertySelector) -> String {
    var a = address(s), v: Unmanaged<CFString>?, n = UInt32(MemoryLayout<Unmanaged<CFString>?>.size)
    return AudioObjectGetPropertyData(o, &a, 0, nil, &n, &v) == noErr ? (v?.takeRetainedValue() as String? ?? "") : ""
}
func list(_ s: AudioObjectPropertySelector) -> [AudioObjectID] {
    var a = address(s), n: UInt32 = 0
    guard AudioObjectGetPropertyDataSize(system, &a, 0, nil, &n) == noErr else { return [] }
    var ids = [AudioObjectID](repeating: 0, count: Int(n) / 4)
    return AudioObjectGetPropertyData(system, &a, 0, nil, &n, &ids) == noErr ? ids : []
}
func hasOutput(_ d: AudioObjectID) -> Bool {
    var a = address(kAudioDevicePropertyStreams, kAudioObjectPropertyScopeOutput), n: UInt32 = 0
    return AudioObjectGetPropertyDataSize(d, &a, 0, nil, &n) == noErr && n > 0
}

let args = CommandLine.arguments.dropFirst()
switch (args.first, args.count) {
case ("playing", 2):
    let on = list(kAudioHardwarePropertyProcessObjectList).contains {
        text($0, kAudioProcessPropertyBundleID).hasPrefix(args.last!) && number($0, kAudioProcessPropertyIsRunningOutput) == 1
    }
    print(on ? 1 : 0)
case ("output", 1):
    print(text(number(system, kAudioHardwarePropertyDefaultOutputDevice), kAudioDevicePropertyDeviceUID))
case ("on", 2):
    print(text(number(system, kAudioHardwarePropertyDefaultOutputDevice), kAudioObjectPropertyName).hasPrefix(args.last!) ? 1 : 0)
case ("speaker", 2):
    let current = number(system, kAudioHardwarePropertyDefaultOutputDevice)
    let isSpeaker = { (d: AudioObjectID) in hasOutput(d) && text(d, kAudioObjectPropertyName).hasPrefix(args.last!) }
    let found = isSpeaker(current) ? "output" : list(kAudioHardwarePropertyDevices).contains(where: isSpeaker) ? "connected" : "gone"
    print(found, text(current, kAudioDevicePropertyDeviceUID))
case ("builtin", 1):
    guard let id = list(kAudioHardwarePropertyDevices).first(where: {
        hasOutput($0) && number($0, kAudioDevicePropertyTransportType) == kAudioDeviceTransportTypeBuiltIn
    }) else { exit(1) }
    print(text(id, kAudioDevicePropertyDeviceUID))
case ("alerts", 1):
    print(text(number(system, kAudioHardwarePropertyDefaultSystemOutputDevice), kAudioDevicePropertyDeviceUID))
case ("output", 2):
    let want = args.last!
    guard var id = list(kAudioHardwarePropertyDevices).first(where: {
        hasOutput($0) && (text($0, kAudioDevicePropertyDeviceUID) == want || text($0, kAudioObjectPropertyName).hasPrefix(want))
    }) else { print("no such output"); exit(1) }
    var a = address(kAudioHardwarePropertyDefaultOutputDevice)
    var alerts = number(system, kAudioHardwarePropertyDefaultSystemOutputDevice)
    guard AudioObjectSetPropertyData(system, &a, 0, nil, 4, &id) == noErr else { exit(1) }
    // macOS can move alert sounds along with it: put them back where they were
    var b = address(kAudioHardwarePropertyDefaultSystemOutputDevice)
    for _ in 0..<10 {
        usleep(50_000)
        if number(system, kAudioHardwarePropertyDefaultSystemOutputDevice) != alerts { AudioObjectSetPropertyData(system, &b, 0, nil, 4, &alerts) }
    }
default:
    print("usage: soundctl playing BUNDLE_ID | output [NAME_OR_ID] | on NAME | speaker NAME | builtin | alerts"); exit(2)
}
