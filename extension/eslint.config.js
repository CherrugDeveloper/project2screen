import js from '@eslint/js';

// GJS/GNOME Shell 的全域物件不在 `globals` 套件裡，列出實際用到的。
export default [
    js.configs.recommended,
    {
        languageOptions: {
            ecmaVersion: 2024,
            sourceType: 'module',
            globals: {
                console: 'readonly',
                log: 'readonly',
                logError: 'readonly',
                imports: 'readonly',
            },
        },
        rules: {
            'no-unused-vars': ['error', {argsIgnorePattern: '^_'}],
        },
    },
];
