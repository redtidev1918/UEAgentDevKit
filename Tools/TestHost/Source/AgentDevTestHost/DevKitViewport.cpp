#include "DevKitViewport.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "HAL/FileManager.h"
#include "ImageUtils.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"

FString UDevKitViewport::CaptureGameFrame(UWorld* World, int32 Index)
{
    if (!World || World->WorldType != EWorldType::PIE || Index < 0)
        return {};
    UGameViewportClient* Client = World->GetGameViewport();
    if (!Client || !Client->Viewport)
        return {};
    FViewport* Viewport = Client->Viewport;
    const FIntPoint Size = Viewport->GetSizeXY();
    TArray<FColor> Pixels;
    if (Size.X <= 0 || Size.Y <= 0 || !Viewport->ReadPixels(Pixels) || Pixels.Num() != Size.X * Size.Y)
        return {};
    for (FColor& Pixel : Pixels)
        Pixel.A = 255;
    TArray64<uint8> Data;
    FImageUtils::PNGCompressImageArray(Size.X, Size.Y, Pixels, Data);
    const FString Folder = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir() / TEXT("DevKitFrames"));
    IFileManager::Get().MakeDirectory(*Folder, true);
    const FString Path = Folder / FString::Printf(TEXT("frame_%06d.png"), Index);
    return FFileHelper::SaveArrayToFile(Data, *Path) ? Path : FString();
}
