import { test, expect } from '@playwright/test'
import { readFile } from 'node:fs/promises'

// Serve the production build from memory: no backend, server or open network ports.
test.beforeEach(async ({ context }) => {
  await context.route('**/*', async route => {
    const pathname = new URL(route.request().url()).pathname
    const asset = /^\/assets\/[\w.-]+\.(js|css)$/.test(pathname)
    const file = new URL(`../../.cache/theme-build/${asset ? pathname.slice(1) : 'index.html'}`, import.meta.url)
    const contentType = asset ? (pathname.endsWith('.css') ? 'text/css' : 'application/javascript') : 'text/html'
    await route.fulfill({ body: await readFile(file), contentType })
  })
})

async function prepare(page, { role = 'admin', blocked = false } = {}) {
  await page.addInitScript(({ blocked }) => {
    localStorage.setItem('access_token', 'theme-test')
    if (blocked) {
      const original = Storage.prototype.setItem
      Storage.prototype.setItem = function (key, value) {
        if (key.startsWith('gin:appearance:')) throw new DOMException('Blocked', 'SecurityError')
        return original.call(this, key, value)
      }
    }
  }, { blocked })
  await page.route('**/api/**', route => {
    const pathname = new URL(route.request().url()).pathname
    let body = {}
    if (pathname.endsWith('/me')) body = { id: role, empresa_id: 'demo', nombre: 'Usuario demo', rol: role }
    if (pathname.endsWith('/mi-empresa')) body = { nombre: 'Tienda demo', plan: 'basic', dias_trial_restantes: 0 }
    if (/\/productos\/?$/.test(pathname)) body = { tienda: 'Tienda demo', inventario: [{ id: 1, nombre: 'Arroz Diana', codigo_barras: '123', precio_venta: 3500, cantidad_actual: 8, unidad_medida: 'unidad' }] }
    return route.fulfill({ json: body })
  })
  await page.emulateMedia({ colorScheme: 'light' })
  await page.goto('/inventario')
  await expect(page.getByText('Arroz Diana', { exact: true })).toBeVisible()
}

for (const width of [360, 1280]) {
  test(`Día/Noche, carrito y persistencia a ${width}px`, async ({ page }, testInfo) => {
    await page.setViewportSize({ width, height: 900 })
    await prepare(page)
    if (width === 360) await page.locator('header button').first().click()
    await page.getByRole('button', { name: 'Noche', exact: true }).click()
    await expect(page.locator('.app-theme')).toHaveAttribute('data-theme', 'night')
    await expect(page.getByRole('button', { name: 'Noche', exact: true })).toHaveAttribute('aria-pressed', 'true')
    await page.screenshot({ path: testInfo.outputPath('night-menu.png') })
    if (width === 360) await page.locator('aside button').first().click()
    await expect(page.getByText('Arroz Diana', { exact: true })).toHaveCSS('color', 'rgb(226, 232, 240)')
    await page.getByRole('button', { name: 'Agregar', exact: true }).click()
    await expect(page.getByRole('heading', { name: 'Carrito' })).toBeVisible()
    await expect(page.getByRole('heading', { name: 'Carrito' }).locator('../..')).toHaveCSS('background-color', 'rgb(30, 41, 59)')
    await page.screenshot({ path: testInfo.outputPath('night-cart.png') })
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
    await page.reload()
    await expect(page.locator('.app-theme')).toHaveAttribute('data-theme', 'night')
    await page.getByRole('button', { name: '+ Producto', exact: true }).click()
    await expect(page.locator('input[name="nombre"]')).toHaveCSS('background-color', 'rgb(23, 32, 51)')
    await expect(page.locator('input[name="nombre"]')).toHaveCSS('color', 'rgb(226, 232, 240)')
    await page.screenshot({ path: testInfo.outputPath('night-form.png') })
    await page.getByRole('button', { name: 'Cerrar modal de producto' }).click()
    if (width === 360) await page.locator('header button').first().click()
    await page.getByRole('button', { name: 'Día', exact: true }).click()
    await expect(page.locator('.app-theme')).toHaveAttribute('data-theme', 'day')
    await page.screenshot({ path: testInfo.outputPath('day-menu.png') })
  })
}

test('Sistema sigue el dispositivo; selección manual tiene prioridad', async ({ page }) => {
  await prepare(page)
  await page.emulateMedia({ colorScheme: 'dark' })
  await expect(page.locator('.app-theme')).toHaveAttribute('data-theme', 'night')
  await page.getByRole('button', { name: 'Día', exact: true }).click()
  await expect(page.locator('.app-theme')).toHaveAttribute('data-theme', 'day')
  await page.getByRole('button', { name: 'Sistema', exact: true }).click()
  await expect(page.locator('.app-theme')).toHaveAttribute('data-theme', 'night')
  await page.emulateMedia({ colorScheme: 'light' })
  await expect(page.locator('.app-theme')).toHaveAttribute('data-theme', 'day')
})

test('Cajero puede elegir; no hereda el tema de otra cuenta', async ({ page }) => {
  await prepare(page, { role: 'tendero' })
  await page.evaluate(() => localStorage.setItem('gin:appearance:demo:admin', 'night'))
  await page.reload()
  await expect(page.locator('.app-theme')).toHaveAttribute('data-theme', 'day')
  await page.getByRole('button', { name: 'Noche', exact: true }).click()
  expect(await page.evaluate(() => localStorage.getItem('gin:appearance:demo:tendero'))).toBe('night')
})

test('Almacenamiento bloqueado no impide cambiar el tema', async ({ page }) => {
  await prepare(page, { blocked: true })
  await page.getByRole('button', { name: 'Noche', exact: true }).click()
  await expect(page.locator('.app-theme')).toHaveAttribute('data-theme', 'night')
})
