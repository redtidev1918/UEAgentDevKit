#pragma once

#include "Kismet/BlueprintFunctionLibrary.h"
#include "DevKitViewport.generated.h"

UCLASS()
class UDevKitViewport : public UBlueprintFunctionLibrary
{
    GENERATED_BODY()
public:
    UFUNCTION(BlueprintCallable, Category="DevKit")
    static FString CaptureGameFrame(UWorld* World, int32 Index);
};
