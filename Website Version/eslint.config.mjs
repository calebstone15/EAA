export default [
    {
        files: ['**/*.js'],
        languageOptions: {
            sourceType: 'script',
            globals: {
                window: 'readonly',
                document: 'readonly',
                console: 'readonly',
                Chart: 'readonly',
                Papa: 'readonly',
                toast: 'readonly',
                Utils: 'readonly',
                ModalManager: 'readonly',
                PromptDialog: 'readonly',
                setTimeout: 'readonly'
            }
        },
        rules: {
            'no-unused-vars': 'warn',
            'no-undef': 'warn'
        }
    }
];
