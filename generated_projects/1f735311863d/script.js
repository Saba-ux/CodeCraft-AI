// script.js

// Global state
let displayElement = null;
let resultDisplayed = false;

// Initialize calculator on DOMContentLoaded
function initCalculator() {
    // Cache display element
    displayElement = document.getElementById('calculator-display');

    // Attach click listeners to all calculator buttons
    const buttons = document.querySelectorAll('.calc-button');
    buttons.forEach(btn => btn.addEventListener('click', handleButtonClick));

    // Attach keyboard listener
    document.addEventListener('keydown', handleKeyPress);
}

// Handle button click events
function handleButtonClick(event) {
    const key = event.currentTarget.dataset.key;

    if (!key) return;

    if (key === 'C') {
        clearDisplay();
        return;
    }

    if (key === 'Back') {
        // Backspace handling
        const current = displayElement.textContent;
        displayElement.textContent = current.slice(0, -1);
        resultDisplayed = false;
        return;
    }

    if (key === '=') {
        const expr = displayElement.textContent;
        const result = evaluateExpression(expr);
        displayElement.textContent = result;
        resultDisplayed = true;
        return;
    }

    // For any other key (digits, decimal, operators)
    // If a result is currently displayed and the next key is a digit or decimal, start fresh
    if (resultDisplayed && isDigit(key) || key === '.') {
        clearDisplay();
        resultDisplayed = false;
    }

    if (isOperator(key)) {
        handleOperatorInput(key);
    } else if (key === '.') {
        handleDecimalInput();
    } else {
        // Digit
        displayElement.textContent += key;
    }
}

// Handle keyboard input
function handleKeyPress(event) {
    const key = event.key;
    let mappedKey = null;

    if (key >= '0' && key <= '9') {
        mappedKey = key;
    } else if (key === '.' ) {
        mappedKey = '.';
    } else if (key === '+' || key === '-' || key === '*' || key === '/' ) {
        mappedKey = key;
    } else if (key === 'Enter' || key === '=') {
        mappedKey = '=';
    } else if (key === 'Backspace') {
        mappedKey = 'Back';
    } else if (key === 'Escape') {
        mappedKey = 'C';
    } else {
        return; // Unhandled key
    }

    event.preventDefault();

    // Create a synthetic event compatible with handleButtonClick
    const syntheticEvent = {
        currentTarget: {
            dataset: { key: mappedKey }
        }
    };
    handleButtonClick(syntheticEvent);
}

// Helper: clear the display
function clearDisplay() {
    if (displayElement) {
        displayElement.textContent = '';
    }
    resultDisplayed = false;
}

// Helper: evaluate arithmetic expression safely
function evaluateExpression(expr) {
    // Remove any trailing operators
    const sanitizedExpr = expr.replace(/[+\-*/]+$/g, '');

    // Validate characters (digits, operators, decimal point, whitespace)
    if (!/^[0-9+\-*/.\s]+$/.test(sanitizedExpr) || sanitizedExpr.trim() === '') {
        return 'Error';
    }

    try {
        // Use Function constructor for evaluation in a strict context
        // This is safe because we validated the characters above
        const result = Function('"use strict";return (' + sanitizedExpr + ')')();

        if (typeof result !== 'number' || !isFinite(result)) {
            return 'Error';
        }

        // Limit to 10 decimal places and trim unnecessary zeros
        const rounded = Math.round(result * 1e10) / 1e10;
        return String(rounded);
    } catch (e) {
        return 'Error';
    }
}

// Helper: determine if a character is an operator
function isOperator(char) {
    return char === '+' || char === '-' || char === '*' || char === '/';
}

// Helper: determine if a character is a digit
function isDigit(char) {
    return char >= '0' && char <= '9';
}

// Helper: handle operator input with validation
function handleOperatorInput(op) {
    const current = displayElement.textContent;

    if (current === '' && op === '-') {
        // Allow negative number at start
        displayElement.textContent = op;
        return;
    }

    if (current === '') {
        // Do not allow other operators as first character
        return;
    }

    const lastChar = current.slice(-1);
    if (isOperator(lastChar)) {
        // Replace the last operator with the new one
        displayElement.textContent = current.slice(0, -1) + op;
    } else {
        displayElement.textContent += op;
    }
}

// Helper: handle decimal point input ensuring only one per number
function handleDecimalInput() {
    const current = displayElement.textContent;
    // Split by operators to get the current number segment
    const parts = current.split(/[+\-*/]/);
    const lastPart = parts[parts.length - 1];

    if (lastPart.includes('.')) {
        // Already a decimal point in the current number
        return;
    }

    // If the display is empty or ends with an operator, prepend a leading zero
    if (current === '' || isOperator(current.slice(-1))) {
        displayElement.textContent += '0.';
    } else {
        displayElement.textContent += '.';
    }
}
