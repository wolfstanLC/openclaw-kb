#!/usr/bin/env python3
"""
Demo: Intent Predictor - Predict intent from fragments

This demo shows how to predict user intent from partial input.
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pkg.predictor import IntentPredictor


def demo_predict(predictor):
    """Demo: Predict intent from various inputs."""
    print("=" * 60)
    print("Demo: Intent Prediction")
    print("=" * 60)

    test_queries = [
        # Fragment queries
        "yesterday's thing",
        "send the report to Li Cheng",
        "find the document from last week",
        "create a new file",
        "search for github trending",

        # Full queries
        "analyze the project status",
        "generate a weekly report",
        "deploy the code to production",
        "review my pull request",

        # Chinese
        "把昨天的分析发给李诚",
        "查找 GitHub 热门项目",
    ]

    for query in test_queries:
        print(f"\n📝 Input: '{query}'")
        prediction = predictor.predict(query)

        print(f"   🎯 Intent: {prediction.intent}")
        print(f"   📊 Confidence: {prediction.confidence:.1%}")

        if prediction.params:
            params_str = ', '.join(f"{k}={v}" for k, v in prediction.params.items())
            print(f"   ⚙️  Params: {params_str}")

        # Visual confidence indicator
        if prediction.confidence >= 0.8:
            print(f"   ✅ HIGH CONFIDENCE - Ready to execute")
        elif prediction.confidence >= 0.5:
            print(f"   ⚠️  MEDIUM CONFIDENCE - Verify before execution")
        else:
            print(f"   ❌ LOW CONFIDENCE - Need more context")


def demo_explain(predictor):
    """Demo: Explain prediction logic."""
    print("\n" + "=" * 60)
    print("Demo: Prediction Explanation")
    print("=" * 60)

    query = "send the report to Li Cheng"
    print(f"\n📝 Input: '{query}'")

    prediction = predictor.predict(query)

    print(f"""
🎯 Prediction Details:
   Intent: {prediction.intent}
   Confidence: {prediction.confidence:.1%}
   Pattern Matched: {prediction.pattern_matched or '(default)'}
   Explanation: {prediction.explanation}

📖 How it works:
   1. Pattern matching against {len(predictor.INTENT_PATTERNS)} known patterns
   2. Entity extraction (recipient='Li Cheng')
   3. Time context detection (if applicable)
   4. Confidence calculation based on pattern strength
""")


def demo_suggestions(predictor):
    """Demo: Get intent suggestions."""
    print("\n" + "=" * 60)
    print("Demo: Intent Suggestions")
    print("=" * 60)

    partials = ["send", "find", "create", "analyze"]

    for partial in partials:
        suggestions = predictor.get_suggestions(partial)
        print(f"\n📝 Partial: '{partial}'")
        if suggestions:
            print(f"   💡 Suggestions: {', '.join(suggestions)}")
        else:
            print(f"   (no suggestions)")


def demo_time_context(predictor):
    """Demo: Time context detection."""
    print("\n" + "=" * 60)
    print("Demo: Time Context Detection")
    print("=" * 60)

    time_queries = [
        "find yesterday's files",
        "send today's report",
        "review tomorrow's tasks",
        "what did I do last week",
    ]

    for query in time_queries:
        print(f"\n📝 Input: '{query}'")
        prediction = predictor.predict(query)
        time_value = prediction.params.get('time', '(not detected)')
        print(f"   🕐 Time detected: {time_value}")


def main():
    print("""
╔══════════════════════════════════════════════════════════════╗
║          OpenClawKB - Intent Predictor Demo               ║
║                                                              ║
║  Predict complete intent from fragments                     ║
║  "send the thing" → send_to_person(recipient=?)           ║
╚══════════════════════════════════════════════════════════════╝
""")

    predictor = IntentPredictor(db_path="/tmp/demo_predictor.db")

    demo_predict(predictor)
    demo_explain(predictor)
    demo_suggestions(predictor)
    demo_time_context(predictor)

    print("\n✅ Demo complete!")
    print("\nNext steps:")
    print("  1. Try: ./pkg intent predict 'your fragment here'")
    print("  2. Try: ./pkg intent suggest 'send'")


if __name__ == '__main__':
    main()
