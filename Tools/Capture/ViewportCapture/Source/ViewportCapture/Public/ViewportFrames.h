#pragma once
#include "Kismet/BlueprintFunctionLibrary.h"
#include "ViewportFrames.generated.h"
UCLASS()
class UViewportFrames : public UBlueprintFunctionLibrary
{
    GENERATED_BODY()
  public:
    UFUNCTION(BlueprintCallable, Category = "Test") static bool BeginFrames(UWorld *World, FString Run);
    UFUNCTION(BlueprintCallable, Category = "Test") static void TakeFrame(double WallTime);
    UFUNCTION(BlueprintCallable, Category = "Test") static void FinishFrames();
};
