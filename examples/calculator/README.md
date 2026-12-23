# SimpleCalculator

## Description
A minimal web‑based calculator that performs basic arithmetic operations with decimal support. It features a clean, responsive UI, clear button, and full keyboard interaction.

## Tech Stack
- **HTML5**
- **CSS3**
- **Vanilla JavaScript**

## Features
- Addition, subtraction, multiplication, division
- Decimal number input
- Clear (reset) button
- Responsive layout for desktop and mobile devices
- Keyboard support for numbers, operators, Enter (=), Backspace, and Escape (clear)

## Setup Instructions
1. Clone or download the repository.  
2. Open `index.html` in any modern web browser (Chrome, Firefox, Edge, Safari). No build steps or server are required.

## Usage

### Button Layout
| Row | Buttons |
|-----|---------|
| Clear | **C** |
| Operators | **÷** ( / ), **×** ( * ), **−** ( - ), **+** ( + ) |
| Digits | **7 8 9**, **4 5 6**, **1 2 3**, **0** |
| Misc | **.** (decimal), **=** (equals) |

- Click any button to input the corresponding character.
- The display (`#calculator-display`) shows the current expression or result.
- Press **C** to clear the display.
- Press **=** (or the **Enter** key) to evaluate the expression.

### Keyboard Shortcuts
| Key | Action |
|-----|--------|
| `0`‑`9` | Input digit |
| `.` | Decimal point |
| `+` `-` `*` `/` | Operators |
| `Enter` or `=` | Evaluate (`=`) |
| `Backspace` | Delete last character |
| `Escape` | Clear display (`C`) |

The calculator automatically handles consecutive operators, replaces the last operator with a new one, and prevents multiple decimal points in a single number.

### Decimal Support
- Only one decimal point is allowed per number segment.
- If a decimal is entered at the start of a number or after an operator, a leading zero is added automatically (e.g., typing `.` results in `0.`).

### Clear Function
- The **C** button or **Escape** key resets the display to an empty state, ready for a new calculation.

## Responsive Design
- The layout adapts to screen widths down to 600 px.
- Buttons and display size shrink proportionally on smaller devices, ensuring comfortable touch interaction on mobile.

## Browser Compatibility
Works in all modern browsers that support HTML5, CSS3, and ES6 JavaScript:
- Google Chrome
- Mozilla Firefox
- Microsoft Edge
- Apple Safari

No external libraries or dependencies are required.
