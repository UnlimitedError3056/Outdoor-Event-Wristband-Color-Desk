# IBM Bob Usage Guide - Outdoor Event Wristband Color Desk

This document details how **IBM Bob** was utilized to design, architect, and implement the **Outdoor Event Wristband Color Desk** application.

## 1. Role & Persona Definition
IBM Bob operated as a **Senior Python Desktop Application Developer** specializing in event-driven state management, dynamic row layout generation, and numeric aggregation panels using Python Tkinter.

## 2. Prompt Engineering Strategy
Bob was directed using a structured prompt frame focused on code modularity and runtime reliability:
* **Zero External Dependencies:** Restricted standard library imports to `tkinter` and `json` for universal cross-platform execution.
* **Component Architecture:** Divided UI logic into three primary sections:
  1. **Group Control Panel:** Handles dynamic row addition, removal, and entry bindings.
  2. **Color Palette Manager:** Maps color selections to group rows with instant canvas swatch updates.
  3. **Aggregator Engine:** Dynamically sums headcount numbers and group counts on key-release events.

## 3. Iterative Refinement & Collaboration Workflow
1. **Dynamic Frame Binding:** Bob built a custom scrollable frame structure allowing event organizers to seamlessly add or remove group entries without breaking tab navigation.
2. **Real-time Tallies:** Tightly bound entry field changes (`<KeyRelease>`) to automatically update color tally totals across all categories.
3. **Data Serialization:** Implemented a lightweight JSON export function allowing event managers to save wristband inventory allocations locally.

## 4. Verification & Testing
Validated against edge cases including zero inputs, non-numeric character handling, dynamic deletion of middle rows, and proper total updates.