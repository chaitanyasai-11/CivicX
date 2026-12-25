import React, { useEffect, useRef, useState } from "react";
import { AlertCircle, Camera, Video, X } from "lucide-react";
import { MAX_EVIDENCE_BYTES } from "../../config/designTokens";
import { Button } from "../shared/Button";

interface CameraCaptureProps {
  initialMode?: "camera" | "upload";
  onFileSelected: (file: File, captureSource: "camera", captureTimestamp: string) => void;
  onCameraOpenChange?: (isOpen: boolean) => void;
}

/**
 * Provides live rear-camera capture on mobile and webcam capture on desktop.
 * Saved-file and gallery selection are intentionally unavailable.
 */
export const CameraCapture: React.FC<CameraCaptureProps> = ({
  onFileSelected,
  onCameraOpenChange,
}) => {
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const [webcamOpen, setWebcamOpen] = useState(false);
  const [cameraError, setCameraError] = useState<string | null>(null);

  const stopWebcam = () => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }
    setWebcamOpen(false);
    onCameraOpenChange?.(false);
  };

  useEffect(() => {
    return () => {
      if (streamRef.current) {
        streamRef.current.getTracks().forEach((track) => track.stop());
      }
    };
  }, []);

  const validateAndEmitFile = (file: File | undefined | null, captureTimestamp: string) => {
    if (!file) return;
    if (file.size <= 0) {
      setCameraError("The live camera capture appears to be empty. Please try again.");
      return;
    }
    if (file.size > MAX_EVIDENCE_BYTES) {
      setCameraError("The live camera capture exceeds the 10 MB limit. Please try again.");
      return;
    }
    stopWebcam();
    onFileSelected(file, "camera", captureTimestamp);
  };

  const handleOpenWebcam = async () => {
    setCameraError(null);
    if (!navigator.mediaDevices?.getUserMedia) {
      setCameraError(
        "Camera access is required to submit verified live evidence. Please allow camera permission and try again.",
      );
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: { ideal: "environment" } },
        audio: false,
      });
      streamRef.current = stream;
      setWebcamOpen(true);
      onCameraOpenChange?.(true);
      requestAnimationFrame(() => {
        if (videoRef.current) {
          videoRef.current.srcObject = stream;
        }
      });
    } catch {
      setCameraError(
        "Camera access is required to submit verified live evidence. Please allow camera permission and try again.",
      );
    }
  };

  const handleCaptureFrame = () => {
    const captureTimestamp = new Date().toISOString();
    const video = videoRef.current;
    if (!video || !video.videoWidth || !video.videoHeight) {
      setCameraError("Camera feed is still initializing. Please try capturing again.");
      return;
    }
    const canvas = document.createElement("canvas");
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
    canvas.toBlob(
      (blob) => {
        if (!blob) {
          setCameraError("Unable to capture photo frame. Please try again.");
          return;
        }
        const capturedFile = new File([blob], `civicx-capture-${Date.now()}.jpg`, {
          type: "image/jpeg",
        });
        validateAndEmitFile(capturedFile, captureTimestamp);
      },
      "image/jpeg",
      0.92,
    );
  };

  return (
    <section
      aria-label="Evidence capture"
      className="rounded-3xl border border-[#E2E8F0] bg-white p-5 sm:p-6 shadow-xs space-y-4"
    >
      <div>
        <h2 className="text-base sm:text-lg font-bold text-[#0F172A]">Capture Live Photo Evidence</h2>
        <p className="mt-0.5 text-xs sm:text-sm text-[#64748B]">
          Show the civic problem clearly. Only a fresh live camera capture is accepted.
        </p>
      </div>

      {webcamOpen ? (
        <div className="space-y-3 rounded-2xl border border-slate-200 bg-slate-950 p-3">
          <div className="relative overflow-hidden rounded-xl bg-black">
            <video
              ref={videoRef}
              autoPlay
              playsInline
              muted
              className="w-full max-h-[360px] object-cover"
            />
          </div>
          <div className="flex flex-wrap items-center justify-between gap-2">
            <Button type="button" variant="outline" size="md" onClick={stopWebcam} className="bg-white">
              <X className="h-4 w-4" aria-hidden="true" />
              Close Camera
            </Button>
            <Button type="button" variant="primary" size="md" onClick={handleCaptureFrame}>
              <Camera className="h-4 w-4" aria-hidden="true" />
              Take Photo
            </Button>
          </div>
        </div>
      ) : (
        <div className="flex flex-col items-center justify-center rounded-2xl border border-[#E2E8F0] bg-[#F8FAFC] px-5 py-8 text-center">
          <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-blue-50 text-[#2563EB] border border-blue-100">
            <Camera className="h-7 w-7" aria-hidden="true" />
          </div>
          <p className="mt-3 text-sm font-semibold text-[#0F172A]">Open your live camera to capture evidence</p>
          <p className="mt-1 text-xs text-[#64748B]">
            Rear camera is preferred on mobile devices. Saved files and gallery uploads are disabled.
          </p>
          <p className="mt-2 text-xs font-medium text-[#0F172A]">
            Use your rear camera outdoors on the actual issue — photos of screens or printed images will be rejected.
          </p>
          <div className="mt-5 w-full max-w-md">
            <Button type="button" variant="primary" fullWidth onClick={() => void handleOpenWebcam()}>
              <Video className="h-4 w-4" aria-hidden="true" />
              Open Live Camera
            </Button>
          </div>
        </div>
      )}

      {cameraError ? (
        <div
          role="alert"
          className="flex items-start gap-2.5 rounded-xl border border-amber-200 bg-amber-50 px-3.5 py-2.5 text-xs sm:text-sm text-amber-900"
        >
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-[#D97706]" aria-hidden="true" />
          <span>{cameraError}</span>
        </div>
      ) : null}
    </section>
  );
};
