"""ScreenCaptureKit window identity and standalone recording."""
from collections import Counter
from pathlib import Path
import subprocess
from threading import Event
import time

import psutil

try:
    import CoreMedia
    import objc
    import Quartz
    import ScreenCaptureKit as SCK
    from AppKit import NSApplication, NSApplicationActivationPolicyProhibited
    from Foundation import NSDate, NSObject, NSRunLoop, NSURL
except ImportError as exc:
    raise ValueError("Install ueagentdevkit[media] for macOS window capture") from exc


def _wait(event, seconds):
    deadline = time.monotonic() + seconds
    loop = NSRunLoop.currentRunLoop()
    while not event.is_set() and time.monotonic() < deadline:
        loop.runUntilDate_(NSDate.dateWithTimeIntervalSinceNow_(0.02))
    return event.is_set()


def _await_callback(request):
    done = Event()
    result = []

    def complete(*values):
        result.extend(values)
        done.set()

    request(complete)
    if not _wait(done, 15):
        raise ValueError("ScreenCaptureKit did not respond within 15 seconds")
    error = result.pop()
    if error is not None:
        raise ValueError(str(error.localizedDescription()))
    return result


def window_matches(executable):
    if not Quartz.CGPreflightScreenCaptureAccess():
        raise ValueError("Allow Screen & System Audio Recording for the app running ueagent, then reopen it")
    executable = executable.resolve(strict=True)
    get_content = SCK.SCShareableContent.getShareableContentExcludingDesktopWindows_onScreenWindowsOnly_completionHandler_
    content, = _await_callback(lambda complete: get_content(True, True, complete))
    matches = []
    for window in content.windows():
        owner = window.owningApplication()
        if not owner or window.windowLayer() != 0:
            continue
        pid = owner.processID()
        try:
            path = Path(psutil.Process(pid).exe()).resolve(strict=True)
        except (psutil.Error, OSError):
            continue
        if path == executable:
            matches.append((dict(pid=pid, hwnd=window.windowID(), title=str(window.title() or ""),
                                 executable=str(path)), window))
    return matches


def _owns_window(pid, window_id):
    windows = Quartz.CGWindowListCopyWindowInfo(Quartz.kCGWindowListOptionIncludingWindow, window_id)
    return any(
        window.get(Quartz.kCGWindowNumber) == window_id and window.get(Quartz.kCGWindowOwnerPID) == pid
        for window in windows or ()
    )


def record_window(ff, args, dest, info):
    if not hasattr(SCK, "SCRecordingOutput"):
        raise ValueError("Independent ScreenCaptureKit recording requires macOS 15 or later")
    if args.encoder != "libx264":
        raise ValueError("Use --encoder libx264 on macOS")
    # Initializing AppKit must leave the captured app active in Stage Manager.
    NSApplication.sharedApplication().setActivationPolicy_(NSApplicationActivationPolicyProhibited)
    targets = [window for identity, window in window_matches(args.exe) if identity == info["target"]]
    if len(targets) != 1:
        raise ValueError("Selected Unreal window disappeared or changed owner")
    target = targets[0]
    owner = psutil.Process(args.pid)
    if Path(owner.exe()).resolve(strict=True) != args.exe.resolve(strict=True):
        raise ValueError("Selected Unreal window changed owner")
    native = dest.resolve() / "sck-source.mp4"
    frame = target.frame()
    if min(frame.size.width, frame.size.height) <= 0:
        raise ValueError("Selected window has no drawable surface")

    class RecordingDelegate(NSObject, protocols=[objc.protocolNamed("SCRecordingOutputDelegate"),
                                                  objc.protocolNamed("SCStreamOutput")]):
        def stream_didOutputSampleBuffer_ofType_(self, stream, sample, output_type):
            attachments = CoreMedia.CMSampleBufferGetSampleAttachmentsArray(sample, False)
            status = attachments[0].get(SCK.SCStreamFrameInfoStatus) if attachments else None
            self.frames[str(status)] += 1

        def recordingOutputDidStartRecording_(self, output):
            self.started.set()

        def recordingOutputDidFinishRecording_(self, output):
            self.finished.set()

        def recordingOutput_didFailWithError_(self, output, error):
            self.failure = str(error)
            self.started.set()
            self.finished.set()

    delegate = RecordingDelegate.alloc().init()
    delegate.started, delegate.finished, delegate.failure = Event(), Event(), None
    delegate.frames = Counter()
    config = SCK.SCStreamConfiguration.alloc().init()
    config.setWidth_(args.width)
    config.setHeight_(max(2, round(args.width * frame.size.height / frame.size.width / 2) * 2))
    config.setMinimumFrameInterval_(CoreMedia.CMTimeMake(1, args.fps))
    config.setShowsCursor_(False)
    config.setIncludeChildWindows_(True)
    config.setPixelFormat_(int.from_bytes(b"BGRA", "big"))
    config.setCapturesAudio_(True)
    config.setExcludesCurrentProcessAudio_(True)
    config.setSampleRate_(48000)
    config.setChannelCount_(2)
    content_filter = SCK.SCContentFilter.alloc().initWithDesktopIndependentWindow_(target)
    stream = SCK.SCStream.alloc().initWithFilter_configuration_delegate_(content_filter, config, None)
    ok, error = stream.addStreamOutput_type_sampleHandlerQueue_error_(delegate, SCK.SCStreamOutputTypeScreen, None, None)
    if not ok:
        raise ValueError(str(error))
    file_config = SCK.SCRecordingOutputConfiguration.alloc().init()
    file_config.setOutputURL_(NSURL.fileURLWithPath_(str(native)))
    file_config.setOutputFileType_("public.mpeg-4")
    output = SCK.SCRecordingOutput.alloc().initWithConfiguration_delegate_(file_config, delegate)
    ok, error = stream.addRecordingOutput_error_(output, None)
    if not ok:
        raise ValueError(str(error.localizedDescription()))
    info.update(backend="ScreenCaptureKit", audio_scope="owning_application", native_video=native.name)
    _await_callback(stream.startCaptureWithCompletionHandler_)
    try:
        if not _wait(delegate.started, 15):
            raise ValueError("ScreenCaptureKit recording did not start")
        deadline = time.monotonic() + args.seconds
        while not delegate.finished.is_set() and (remaining := deadline - time.monotonic()) > 0:
            _wait(delegate.finished, min(0.5, remaining))
            if not owner.is_running() or not _owns_window(args.pid, args.hwnd):
                raise ValueError("Selected Unreal window disappeared or changed owner during capture")
        if delegate.finished.is_set():
            raise ValueError(delegate.failure or "ScreenCaptureKit stopped recording before the requested interval")
    finally:
        _await_callback(stream.stopCaptureWithCompletionHandler_)
        info["source_frame_statuses"] = dict(delegate.frames)
    if not _wait(delegate.finished, 15) or delegate.failure:
        raise ValueError(delegate.failure or "ScreenCaptureKit did not finalize the recording")
    result = subprocess.run(
        [ff, "-v", "error", "-nostdin", "-n", "-i", str(native), "-map", "0:v:0", "-map", "0:a:0",
         "-c:v", args.encoder, "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart",
         str(dest / "window.mp4")],
        capture_output=True, text=True, errors="replace", timeout=max(60, args.seconds * 2),
    )
    if result.returncode:
        raise ValueError("Cannot encode ScreenCaptureKit recording: " + result.stderr.strip())
