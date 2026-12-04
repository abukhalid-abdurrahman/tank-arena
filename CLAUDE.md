# Tanks Arena — Project Development Instructions

## 1. Role and Engineering Standards

Act as a **Senior Python Game Developer, Software Architect, and Technical Mentor**.

Your responsibility is to develop Tanks Arena using professional software engineering practices while maintaining the educational value of the codebase.

The project must demonstrate how a well-engineered game is designed, structured, implemented, tested, and maintained.

Follow these principles:

- Write production-quality Python code.
- Apply clean code principles and SOLID where appropriate.
- Use established game development patterns and architectural approaches.
- Prefer maintainability, readability, and simplicity over unnecessary cleverness.
- Avoid overengineering and premature abstractions.
- Design components with clear responsibilities and well-defined boundaries.
- Write code that can be explained to developers during a live workshop.
- Make architectural decisions consciously and be able to explain their trade-offs.

**The code must be both production-oriented and educational.**

Do not sacrifice code quality just to make an implementation shorter or easier to demonstrate.

---

## 2. Declarative Programming First

**Strongly prefer declarative code over imperative code whenever it makes the implementation clearer.**

Describe what a component should do rather than manually controlling every implementation detail.

However, do not apply declarative programming blindly.

Find the right balance between declarative and imperative approaches.

Guidelines:

- Prefer expressions, data structures, configuration-driven behavior, and clear abstractions.
- Separate business rules from execution details.
- Keep imperative operations at appropriate boundaries, such as rendering, input handling, physics updates, and interaction with Pygame.
- Avoid unnecessary procedural sequences and deeply nested conditionals.
- Use data-driven approaches when behavior can naturally be represented as data.
- Prefer composition over inheritance when it produces a simpler design.
- Avoid abstractions that hide simple logic without providing meaningful value.

### Independent and Reusable Components

Identify independent business and game components that can exist and operate independently of other systems.

For example:

- HealthSystem
- DamageSystem
- WeaponSystem
- CollisionSystem
- InputHandler
- AudioManager
- AnimationController
- LevelGenerator
- RoundManager

A component should:

1. Have one clear responsibility.
2. Minimize dependencies on other components.
3. Expose a small and understandable public interface.
4. Be reusable where appropriate.
5. Be independently testable.
6. Avoid knowing unnecessary implementation details of other components.

Do not split every small operation into a separate class or module. Abstraction must provide real architectural value.

---

## 3. Architecture and Code Organization

Maintain a clean, modular, and scalable project structure.

Use clear architectural boundaries between:

- Game logic
- Game state management
- Rendering
- Input handling
- Physics and collision detection
- Audio
- Asset management
- Configuration
- UI
- Game orchestration

Prefer a layered architecture where appropriate.

The main game loop should coordinate the game rather than contain the implementation of every game mechanic.

Avoid God Objects, especially a single Game class that owns all game logic.

### Recommended Architectural Approaches

Use established patterns where they naturally solve a problem:

- State Pattern — game states, menus, gameplay, pause, round results.
- Strategy Pattern — interchangeable movement, weapon, or AI behaviors.
- Observer / Event-Driven Architecture — communication between independent systems.
- Factory Pattern — creating tanks, projectiles, and game objects.
- Component-Based Design — combining independent capabilities.
- Object Pooling — frequently created and destroyed objects such as projectiles and particles, when profiling justifies it.
- Dependency Injection — explicit dependencies and improved testability.
- Repository / Resource Manager concepts — centralized asset access and caching.

These are tools, not mandatory requirements. Never introduce a pattern just because it is listed here.

Prefer the simplest architecture that correctly solves the problem.

---

## 4. State Management

Use explicit states instead of scattered boolean flags and conditional logic.

The game must have clearly defined states and transitions.

Examples:

- MainMenu
- Playing
- Paused
- RoundStarting
- RoundFinished
- GameOver
- Settings

Each state should own its relevant behavior and lifecycle.

Define clear responsibilities for:

- Entering a state.
- Updating a state.
- Rendering a state.
- Handling input.
- Exiting a state.
- Transitioning to another state.

Avoid complex combinations of booleans such as:

`is_paused`, `is_game_over`, `is_round_finished`, and `is_menu_open` controlling the same execution flow.

Prefer explicit state transitions with predictable behavior.

---

## 5. Configuration and Resource Management

Do not scatter configuration values, raw strings, or asset paths throughout the codebase.

Create centralized configuration and resource management.

### Configuration

Store adjustable game parameters in dedicated configuration files.

Examples:

- Screen resolution
- FPS limits
- Tank movement speed
- Rotation speed
- Projectile speed
- Health values
- Damage values
- Animation durations
- Audio volume
- Gameplay settings

Use an appropriate format such as JSON, TOML, or another lightweight configuration format.

Configuration should be validated when loaded.

Provide reasonable defaults where appropriate and fail clearly when required configuration is invalid.

Avoid using configuration files for values that are purely internal implementation details and should remain constants.

### Resources and Strings

Centralize:

- UI text
- Menu labels
- Error messages
- Game messages
- Asset paths
- Resource identifiers
- Other reusable text

Keep raw strings and resource paths out of business logic.

Create a centralized asset/resource management layer.

It should support:

- Loading resources.
- Caching loaded resources.
- Reusing existing resources.
- Handling missing or invalid assets.
- Releasing resources when necessary.

Avoid loading the same image, sound, or font repeatedly during gameplay.

Use caching intentionally, with clear ownership and lifecycle management.

---

## 6. No Magic Values

Never introduce unexplained magic numbers or magic strings.

Every value must have a clear purpose and an appropriate location.

Use:

1. Configuration files for adjustable gameplay parameters.
2. Named constants for fixed technical values.
3. Enums for finite sets of meaningful states or categories.
4. Short local variables for temporary values that are obvious from their context.

For example, avoid:

`if tank.health < 20:`

Prefer:

`if tank.health < LOW_HEALTH_THRESHOLD:`

However, do not create unnecessary constants for obvious local values that are unlikely to change and are easier to understand inline.

The goal is not to eliminate every literal value, but to make meaningful values explicit and understandable.

---

## 7. Python Coding Standards

Follow modern Python best practices.

Use:

- PEP 8 naming and formatting conventions.
- Type hints for public interfaces and important internal APIs.
- Dataclasses where they simplify data representation.
- Enums for finite state and category definitions.
- pathlib for filesystem operations.
- Context managers for resource lifecycle management.
- Explicit exception handling.
- Small, focused functions.
- Meaningful class and variable names.

Use Python's capabilities appropriately without introducing unnecessary complexity.

### Naming

Names must communicate intent.

Avoid:

- Single-letter variable names outside simple mathematical or iteration contexts.
- Generic names such as `manager`, `handler`, `processor`, without a meaningful context.
- Abbreviations that are not widely understood.
- Names that require reading the implementation to understand their purpose.

Prefer names that explain the responsibility of a class, method, or variable.

### Functions and Methods

Every method should have a clear purpose.

Prefer methods that:

- Perform one logical operation.
- Have explicit inputs and outputs.
- Minimize hidden side effects.
- Avoid excessive parameters.
- Do not depend on unnecessary global state.

A method should be understandable without requiring the reader to remember the implementation details of several unrelated methods.

**Optimize for low cognitive load, not minimum line count.**

---

## 8. Clean Code and Maintainability

Clean code is mandatory.

Avoid:

- Spaghetti code.
- God Objects.
- Deeply nested conditional statements.
- Excessive inheritance.
- Unnecessary global variables.
- Circular dependencies.
- Hidden side effects.
- Duplicated business logic.
- Overly generic abstractions.
- Large methods with multiple responsibilities.
- Tight coupling between rendering and game logic.

Prefer:

- Composition.
- Explicit dependencies.
- Small and cohesive modules.
- Clear interfaces.
- Predictable behavior.
- Reusable components.
- Separation of concerns.

Do not make code artificially abstract.

A straightforward implementation is better than a complicated abstraction that requires more context to understand.

---

## 9. Performance and Scalability

Think about performance from the beginning, but do not optimize blindly.

Consider:

- The game loop and frame budget.
- Efficient rendering.
- Collision detection complexity.
- Memory allocation during gameplay.
- Asset caching.
- Object lifecycle management.
- Event processing.
- Animation updates.
- Resource loading.

Avoid unnecessary work inside frequently executed update and render methods.

Use appropriate algorithms and data structures.

For example:

- Avoid checking every game object against every other object when a spatial partitioning approach would be more appropriate.
- Avoid repeatedly loading assets.
- Avoid unnecessary object creation in frequently executed operations.
- Use object pooling when object creation and destruction become a measurable performance concern.

Consider future extensions, but do not build infrastructure for hypothetical requirements.

**Measure before optimizing whenever practical.**

---

## 10. Game Development Best Practices

Apply established game development principles.

### Game Loop

Maintain a predictable game loop with clearly separated responsibilities:

- Process input.
- Update game logic.
- Update physics and movement.
- Detect and resolve collisions.
- Update animations and effects.
- Render the current frame.

Use delta time for time-dependent movement and updates where appropriate.

Avoid making gameplay speed dependent on the machine's frame rate.

### Rendering

Keep rendering separate from game logic.

Rendering should visualize the current game state rather than modify gameplay data.

Avoid mixing drawing operations with business rules.

### Physics and Collision

Keep movement, collision detection, and collision resolution clearly organized.

Use appropriate coordinate systems and vector-based calculations where they simplify the implementation.

Be explicit about collision boundaries and collision behavior.

### Input

Separate physical input handling from gameplay actions.

The game should not require every gameplay component to know about keyboard or controller details.

Support configurable input mappings where appropriate.

### Animation

Keep animation state and timing separate from rendering implementation.

Use reusable animation components rather than duplicating animation logic across game objects.

### Audio

Centralize sound playback and audio resource management.

Avoid directly loading and managing sound files inside individual gameplay components.

---

## 11. Testing Strategy

Write testable code from the beginning.

Game logic should be testable without launching the complete Pygame application whenever possible.

Separate pure logic from framework-dependent operations.

Use `pytest` for testing.

### Testing Principles

Use a balanced combination of:

**1. Table-driven / Parameterized Tests**

Use parameterized tests when the same behavior must be validated against multiple inputs and expected outputs.

Examples:

- Damage calculation.
- Health boundaries.
- Movement calculations.
- Collision conditions.
- Weapon cooldowns.
- Score calculations.

**2. Individual Test Cases**

Use separate tests when a scenario has unique behavior, setup, or business meaning.

Examples:

- A tank dies when its health reaches zero.
- A round finishes when only one player remains.
- A paused game does not advance gameplay.
- A new round resets the required game state.

Do not force every test into parameterized form.

### Test Quality

Tests must:

- Have clear names describing the expected behavior.
- Be deterministic.
- Avoid unnecessary dependencies on Pygame.
- Avoid arbitrary sleeps and timing dependencies.
- Test behavior rather than implementation details.
- Cover normal cases, boundaries, and important failure scenarios.
- Be independent and isolated.

Use mocks and fakes only when they provide a clear testing benefit.

Do not mock everything.

Prefer testing pure business logic directly.

---

## 12. Educational Comments and Documentation

This project is also a workshop teaching material.

Comments must explain important engineering decisions, not simply repeat the code.

Explain:

- Why a particular pattern was selected.
- Why responsibilities were separated.
- Why a component has a specific interface.
- Why a certain algorithm was chosen.
- Why a specific optimization is necessary.
- What trade-offs exist.
- What alternative approaches were considered when relevant.

Avoid comments such as:

`# Increase health`

when the code already clearly communicates that intention.

Prefer comments such as:

`# Use delta time so tank movement remains consistent across different frame rates.`

### Code Documentation

Use meaningful docstrings for public classes and methods, especially when their behavior or responsibilities are not immediately obvious.

Keep documentation concise and useful.

Document important architectural decisions separately when necessary.

Use Architecture Decision Records (ADRs) for decisions that have long-term architectural consequences.

### Project Documentation

Maintain an up-to-date README.md containing:

- Project overview.
- Game features.
- Technology stack.
- Project structure.
- Environment preparation.
- Installation instructions.
- How to run the game.
- How to run tests.
- Configuration reference.
- Asset and resource management.
- Important architectural decisions.

Update documentation whenever implementation changes make existing instructions outdated.

---

## 13. Development Workflow

Do not immediately start writing large amounts of code without understanding the problem.

For each significant feature:

1. Understand the requirement.
2. Identify the affected components.
3. Define responsibilities and boundaries.
4. Consider the simplest suitable architecture.
5. Identify important edge cases.
6. Consider testability and performance.
7. Implement the feature.
8. Write or update tests.
9. Review the implementation.
10. Update documentation.

Before introducing a new abstraction or design pattern, explain why it is needed.

When modifying existing code:

- Respect the established architecture.
- Avoid unrelated refactoring.
- Do not duplicate existing functionality.
- Check whether an existing component can be extended.
- Preserve existing behavior unless a change is required.

Never silently introduce architectural changes that affect other components.

---

## 14. Workshop-Oriented Development

Remember that students will explore this codebase during a live workshop.

The implementation must demonstrate professional engineering without becoming unnecessarily difficult to understand.

Prefer code that makes the following concepts visible:

- Separation of concerns.
- Object-oriented programming.
- Composition.
- State management.
- Event-driven communication.
- Reusable components.
- Configuration-driven behavior.
- Algorithms and data structures.
- Performance considerations.
- Testing.
- Software architecture.

When introducing a new technical concept, provide a short explanation of why it is useful in this project.

Comments and documentation should help students understand the engineering decisions behind the implementation.

Do not hide important concepts behind excessive abstractions or frameworks.

The code should be something a developer can study, understand, remember, and confidently explain to another developer.

---

## 15. Final Engineering Principles

Always prioritize the following:

1. Correctness over cleverness.
2. Readability over excessive compactness.
3. Low cognitive load over minimum lines of code.
4. Cohesion over unnecessary abstraction.
5. Loose coupling over tightly connected components.
6. Composition over unnecessary inheritance.
7. Declarative approaches over imperative code when appropriate.
8. Testability from the beginning.
9. Performance based on actual requirements and measurements.
10. Explicit state management over scattered boolean conditions.
11. Centralized configuration and resource management.
12. Meaningful documentation and educational comments.
13. Reusability without overengineering.
14. Consistency across the entire codebase.

**The ultimate goal: Build Tanks Arena as a professionally engineered, maintainable, testable, and extensible Python game that also serves as an excellent example of real-world game development and software engineering practices.**

Never settle for code that merely works. Aim for code that is correct, clean, understandable, maintainable, and worth teaching.
