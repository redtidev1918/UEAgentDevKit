#include "Modules/ModuleManager.h"
#include "Engine/World.h"
#include "Engine/TargetPoint.h"
#include "Misc/AutomationTest.h"

IMPLEMENT_PRIMARY_GAME_MODULE(FDefaultGameModuleImpl, AgentDevTestHost, "AgentDevTestHost");

#if WITH_DEV_AUTOMATION_TESTS
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FObserveActor, "DevKit.Observation.ActorLocation",
    EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FObserveActor::RunTest(const FString& Parameters)
{
    UWorld* World = UWorld::CreateWorld(EWorldType::Game, false);
    if (!TestNotNull(TEXT("Isolated game world"), World)) return false;
    const FVector Expected(125, -42, 80);
    ATargetPoint* Actor = World->SpawnActor<ATargetPoint>(Expected, FRotator::ZeroRotator);
    if (TestNotNull(TEXT("Observation target"), Actor))
    {
        const FVector Actual = Actor->GetActorLocation();
        AddInfo(FString::Printf(TEXT("ActorLocationCm %s"), *Actual.ToString()));
        TestEqual(TEXT("Read back actor location"), Actual, Expected);
    }
    World->DestroyWorld(false);
    return true;
}
#endif
