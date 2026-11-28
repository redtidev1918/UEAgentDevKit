#include "ViewportFrames.h"
#include "Algo/AllOf.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "FrameGrabber.h"
#include "HAL/FileManager.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Modules/ModuleManager.h"
#include "Widgets/SViewport.h"
IMPLEMENT_MODULE(FDefaultModuleImpl, ViewportCapture)
namespace
{
struct FStamp : IFramePayload
{
    double Time;
    uint64 Frame;
};
TUniquePtr<FFrameGrabber> Grab;
TUniquePtr<FArchive> Raw;
FString GCaptureIndexText, Folder;
void Drain()
{
    for (auto &Frame : Grab->GetCapturedFrames())
    {
        auto *Stamp = Frame.GetPayload<FStamp>();
        if (!Stamp || Frame.ColorBuffer.IsEmpty())
            continue;
        Raw->Serialize(Frame.ColorBuffer.GetData(), Frame.ColorBuffer.Num() * sizeof(FColor));
        GCaptureIndexText += FString::Printf(TEXT("%.6f,%llu,%d,%d\n"), Stamp->Time, Stamp->Frame,
                                                 Frame.BufferSize.X, Frame.BufferSize.Y);
    }
}
} // namespace
bool UViewportFrames::BeginFrames(UWorld *World, FString Run)
{
    if (Grab || !World || World->WorldType != EWorldType::PIE ||
        (Run.IsEmpty() || Run.Len() > 32 ||
         !Algo::AllOf(Run, [](TCHAR C) { return C >= TEXT('0') && C <= TEXT('9'); })))
        return false;
    auto *Client = World->GetGameViewport();
    if (!Client || !Client->GetGameViewportWidget().IsValid())
        return false;
    auto View = StaticCastSharedPtr<FSceneViewport>(Client->GetGameViewportWidget()->GetViewportInterface().Pin());
    if (!View.IsValid() || View.Get() != Client->GetGameViewport())
        return false;
    Folder = FPaths::ProjectSavedDir() / TEXT("LiveCapture") / Run;
    IFileManager::Get().MakeDirectory(*Folder, true);
    Raw.Reset(IFileManager::Get().CreateFileWriter(*(Folder / TEXT("video.bgra"))));
    if (!Raw)
        return false;
    GCaptureIndexText = TEXT("time,engine_frame,width,height\n");
    Grab = MakeUnique<FFrameGrabber>(View.ToSharedRef(), View->GetSizeXY());
    Grab->StartCapturingFrames();
    return true;
}
void UViewportFrames::TakeFrame(double WallTime)
{
    if (!Grab)
        return;
    Drain();
    auto Stamp = MakeShared<FStamp, ESPMode::ThreadSafe>();
    Stamp->Time = WallTime;
    Stamp->Frame = GFrameCounter;
    Grab->CaptureThisFrame(Stamp);
}
void UViewportFrames::FinishFrames()
{
    if (!Grab)
        return;
    Grab->StopCapturingFrames();
    Grab->Shutdown();
    Drain();
    Grab.Reset();
    Raw.Reset();
    FFileHelper::SaveStringToFile(GCaptureIndexText, *(Folder / TEXT("frames.csv")),
                                  FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
}
