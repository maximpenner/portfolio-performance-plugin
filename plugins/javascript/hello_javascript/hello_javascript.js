// A plugin as short as possible, to start a new one from.

const text = document.createElement('p');
text.textContent = `Hello! The file ${ppInput.file.label} has ${ppInput.transactions.length} transactions.`;
document.body.append(text);
