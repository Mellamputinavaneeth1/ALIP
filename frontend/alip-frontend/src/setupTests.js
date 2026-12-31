// Adds checks such as expect(element).toHaveTextContent('...')
import '@testing-library/jest-dom';
import { TextDecoder, TextEncoder } from 'util';

// The router needs them, and the test environment does not have them
Object.assign(global, { TextDecoder, TextEncoder });
