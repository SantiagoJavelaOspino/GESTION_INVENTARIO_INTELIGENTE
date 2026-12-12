import { defineConfig } from '@playwright/test'

export default defineConfig({
  testDir: '.',
  testMatch: '*.spec.mjs',
  outputDir: '../.cache/theme-results',
  workers: 1,
  reporter: 'list',
  use: { baseURL: 'http://theme.test', screenshot: 'only-on-failure' },
})
