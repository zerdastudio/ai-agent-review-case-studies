# The rule: is it a defect of zerda-vector-memory 2.0.4?

Every case has been run on 2.0.4 and shows what the list says. The question is only whether that behaviour is a defect of the library.

**YES** if at least one of these holds:
1. a sentence of the README, of the CHANGELOG or of a docstring (or a message printed by the library) says one thing and the code does another, to the letter, even when it is harmless or rare. Quote the sentence;
2. whoever uses the library as the README says gets a wrong answer without a word;
3. it writes a file that is broken.

**NO** if none of the three holds: an object of the user breaks the contract and no sentence promises to notice; the error is clear, nothing is lost and no sentence promises another one; or the documents state that very behaviour.

If two sentences pull in opposite directions, quote both, and answer YES when the behaviour contradicts one of them to the letter. A comment in the code (`#`) is not a document.
