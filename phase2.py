"""Phase 2: Run classification and test routing."""

import sys
from src.database import Database
from src.classifier import classify_all
from src.router import create_router
from src.logger import get_logger

logger = get_logger(__name__)


def run_phase_2():
    """Run Phase 2: Classification + Routing."""
    print("\n" + "="*60)
    print("PHASE 2: TIP CLASSIFICATION & ROUTING")
    print("="*60)

    db = Database()
    logger.info("Phase 2 started")

    try:
        # Step 1: Classify all tips
        print("\n" + "-"*60)
        print("STEP 1: CLASSIFYING TIPS")
        print("-"*60)
        stats = classify_all(db)
        print(f"\n✓ Classification complete:")
        print(f"  Classified {stats['classified']} tips")
        print(f"  Cost: ${stats['total_cost']:.4f}")

        # Step 2: Test routing
        print("\n" + "-"*60)
        print("STEP 2: TESTING ROUTING")
        print("-"*60)

        router = create_router(db)

        # Test case 1: Code generation
        print("\nTest 1: Code Generation (high reasoning, low creativity)")
        tips = router.query_tips('code_generation', reasoning='high',
                                creativity='low', limit=5)
        print(f"  Found {len(tips)} tips:")
        for tip in tips[:3]:
            print(f"    • {tip['tip_idea']} (score: {tip['domain_score']:.2f})")
            print(f"      {tip['insertion_form'][:80]}...")

        # Test case 2: Creative writing
        print("\nTest 2: Longform Writing (medium reasoning, high creativity)")
        tips = router.query_tips('longform_writing', reasoning='medium',
                                creativity='high', limit=5)
        print(f"  Found {len(tips)} tips:")
        for tip in tips[:3]:
            print(f"    • {tip['tip_idea']} (score: {tip['domain_score']:.2f})")
            print(f"      {tip['insertion_form'][:80]}...")

        # Test case 3: Data analysis
        print("\nTest 3: Data Analysis (high reasoning, high factual stakes)")
        tips = router.query_tips('data_analysis', reasoning='high',
                                factual_stakes='high', limit=5)
        print(f"  Found {len(tips)} tips:")
        for tip in tips[:3]:
            print(f"    • {tip['tip_idea']} (score: {tip['domain_score']:.2f})")
            print(f"      {tip['insertion_form'][:80]}...")

        print("\n" + "="*60)
        print("✓ PHASE 2 COMPLETE!")
        print("="*60)
        print("\nRouting system ready! You can now:")
        print("1. Query tips by domain + features")
        print("2. Get ready-to-use insertion forms")
        print("3. Build user prompt classification")

    except Exception as e:
        logger.error(f"Phase 2 error: {e}", exc_info=True)
        print(f"\n✗ Error: {e}")
        sys.exit(1)

    finally:
        db.close()


if __name__ == "__main__":
    run_phase_2()
