/**
 * S4-6 — Recorrido tendero por la interfaz con datos sintéticos (GUIA_DEMO_TENDERO_MVP.md):
 * registro → producto (stock 25) → venta de 4 → stock 21 → dashboard (1 venta, $18.000)
 * → logout (token borrado y API sin token responde 401).
 * Corre en escritorio (1280×800) y en móvil autenticado (360×800); guarda una captura por paso
 * en DEMO_EVIDENCE_DIR/<proyecto>/.
 */
import { test, expect } from '@playwright/test'
import crypto from 'node:crypto'
import fs from 'node:fs'
import path from 'node:path'

const API_URL = process.env.DEMO_API_URL || 'http://127.0.0.1:8000'
const EVIDENCE_DIR = process.env.DEMO_EVIDENCE_DIR

async function snap(page, project, name) {
  if (!EVIDENCE_DIR) return
  const dir = path.join(EVIDENCE_DIR, project)
  fs.mkdirSync(dir, { recursive: true })
  await page.screenshot({ path: path.join(dir, `${name}.png`), fullPage: false })
}

async function irA(page, isMobile, linkText, urlPart) {
  if (isMobile) {
    await page.locator('header button[aria-label="Abrir menú"]').click()
    await page.waitForTimeout(300)
  }
  await page.locator(`aside nav a:has-text("${linkText}")`).click()
  await page.waitForURL(`**/${urlPart}`)
  await page.waitForLoadState('networkidle')
}

test('Recorrido tendero completo con datos sintéticos', async ({ page }, testInfo) => {
  const project = testInfo.project.name
  const isMobile = project.startsWith('mobile')
  const tag = crypto.randomBytes(4).toString('hex')
  const producto = `Panela Huilense Demo ${tag}`

  // 1. Registro por la interfaz
  await page.goto('/registro', { waitUntil: 'networkidle' })
  await page.locator('input[name="nombre_comercial"]').fill(`Minimercado El Huila Demo ${tag}`)
  await page.locator('input[name="nit_o_cedula"]').fill(`900${crypto.randomInt(1000000, 9999999)}-9`)
  await page.locator('input[name="email"]').fill(`demo_${tag}@stress-tienda.com`)
  await page.locator('input[name="password"]').fill('Password123!')
  await snap(page, project, '01-registro')
  await page.locator('button[type="submit"]').click()
  await page.waitForURL('**/dashboard**', { timeout: 20_000 })
  // Onboarding de cuenta nueva: se muestra tras el registro; se documenta y se omite.
  const omitir = page.getByText('Omitir por ahora e ir directo al panel')
  await omitir.waitFor({ state: 'visible', timeout: 10_000 })
  await snap(page, project, '02a-bienvenida')
  await omitir.click()
  await expect(omitir).toBeHidden()
  await page.waitForLoadState('networkidle')
  await snap(page, project, '02-dashboard-inicial')

  // 2. Crear producto (stock 25) desde Inventario
  await irA(page, isMobile, 'Productos', 'inventario')
  await page.locator('main button:has-text("+ Producto")').click()
  const modal = page.locator('[role="dialog"]').first()
  await expect(modal).toBeVisible()
  await modal.locator('input[name="nombre"]').fill(producto)
  await modal.locator('input[name="codigo_barras"]').fill(`7704${crypto.randomInt(100000000, 999999999)}`)
  await modal.locator('input[name="precio_costo"]').fill('3000')
  await modal.locator('input[name="precio_venta"]').fill('4500')
  await modal.locator('input[name="cantidad_actual"]').fill('25')
  await snap(page, project, '03-producto-formulario')
  await modal.locator('button[type="submit"]').click()
  await expect(modal).toBeHidden()
  const card = page.locator('main div', { hasText: producto }).filter({ has: page.locator('button:has-text("Agregar")') }).last()
  await expect(card).toContainText('25 uds')
  await snap(page, project, '04-inventario-stock-25')

  // 3. Venta de 4 unidades desde el carrito
  await card.locator('button:has-text("Agregar")').click()
  await page.locator('header button[title="Abrir mostrador de ventas"]').click()
  const sumar = page.locator(`button[aria-label="Sumar ${producto}"]`)
  for (let i = 0; i < 3; i++) await sumar.click()
  await expect(page.getByText('$18.000').first()).toBeVisible()
  await snap(page, project, '05-carrito-4-unidades')
  await page.locator('button:has-text("Cobrar venta")').click()
  await page.locator('button:has-text("Confirmar venta")').click()
  await expect(page.getByText(/Venta registrada — Total: \$18\.000/)).toBeVisible()
  await snap(page, project, '06-venta-registrada')
  await page.locator('button[aria-label="Cerrar carrito"]').click()
  await page.waitForTimeout(300)

  // 4. Descuento de stock 25 -> 21
  await page.reload({ waitUntil: 'networkidle' })
  const cardDespues = page.locator('main div', { hasText: producto }).filter({ has: page.locator('button:has-text("Agregar")') }).last()
  await expect(cardDespues).toContainText('21 uds')
  await snap(page, project, '07-inventario-stock-21')

  // 5. Dashboard con la venta del día
  await irA(page, isMobile, 'Dashboard', 'dashboard')
  const ventasHoy = page.locator('p:text-is("Ventas hoy")').locator('xpath=..')
  const ingresosHoy = page.locator('p:text-is("Ingresos hoy")').locator('xpath=..')
  await expect(ventasHoy).toContainText('1')
  await expect(ingresosHoy).toContainText('$18.000')
  await snap(page, project, '08-dashboard-venta')

  // 6. Logout: token borrado y la API sin token responde 401
  await page.locator('header button[title="Cerrar sesión"]').click()
  await page.waitForURL('**/login', { timeout: 10_000 })
  expect(await page.evaluate(() => localStorage.getItem('access_token'))).toBeNull()
  const me = await fetch(`${API_URL}/api/v1/me`)
  expect(me.status).toBe(401)
  await snap(page, project, '09-logout-login')
})
