/* ESLint config (legacy, for eslint 8). Primary goal: catch undefined
   identifiers (e.g. a JSX icon/component used but never imported) — these throw
   at runtime, not at Vite build time, so the build alone can't catch them. */
module.exports = {
  root: true,
  env: { browser: true, es2022: true, node: true },
  parserOptions: {
    ecmaVersion: 'latest',
    sourceType: 'module',
    ecmaFeatures: { jsx: true },
  },
  settings: { react: { version: 'detect' } },
  plugins: ['react', 'react-hooks'],
  extends: [
    'eslint:recommended',
    'plugin:react/recommended',
    'plugin:react-hooks/recommended',
  ],
  rules: {
    'no-undef': 'error',          // the bug class we are hunting (variables)
    // react/jsx-no-undef (from plugin:react/recommended) catches the JSX-component
    // variant — e.g. <FileText/> used but not imported. Kept at its default error.
    'react/react-in-jsx-scope': 'off',   // Vite/React 18 automatic JSX runtime
    'react/prop-types': 'off',
    'no-unused-vars': 'warn',
    'no-empty': ['error', { allowEmptyCatch: true }],  // intentional best-effort catches
  },
};
