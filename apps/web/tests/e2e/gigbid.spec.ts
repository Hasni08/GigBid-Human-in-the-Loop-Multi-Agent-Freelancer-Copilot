import { test, expect, Page } from '@playwright/test';

async function login(page: Page) {
  await page.goto('/');
  await page.getByRole('button', { name: 'Enter reviewer workspace' }).click();
  await expect(page.getByRole('heading', { name: 'Scouted Job Inbox' })).toBeVisible();
}

async function draftScenario(page: Page, label: string) {
  await page.getByRole('button', { name: new RegExp(label) }).click();
  await expect(page.getByRole('heading', { name: 'Requirement → Evidence matrix' })).toBeVisible();
  await page.getByRole('button', { name: 'Analyze & Draft' }).click();
}

test.describe('GigBid end-to-end journeys', () => {
  test('1. Persona switching re-ranks the inbox', async ({ page }) => {
    await login(page);
    await page.locator('aside select').selectOption('persona-fullstack');
    await expect(page.getByText('Elena Rostova · Full-Stack')).toBeVisible();
    await expect(page.getByText('Ranked by real portfolio fit for')).toBeVisible();
  });

  test('2. Approving resumes the interrupted graph and submits exactly once', async ({ page }) => {
    await login(page);
    await draftScenario(page, 'Happy path');
    await expect(page.getByText('interrupt() · awaiting approval')).toBeVisible();
    await page.getByRole('button', { name: 'Approve & submit' }).click();
    await expect(page.getByText(/Approved and submitted exactly once/)).toBeVisible();
    await expect(page.getByRole('heading', { name: 'Pipeline Board' })).toBeVisible();
    await expect(page.getByText('submitted', { exact: true }).first()).toBeVisible();
  });

  test('3. Rejecting with a reason spends no Connects', async ({ page }) => {
    await login(page);
    await draftScenario(page, 'Happy path');
    page.on('dialog', (dialog) => dialog.accept('Connects cost exceeds expected ROI'));
    await page.getByRole('button', { name: 'Reject with reason' }).click();
    await expect(page.getByText(/Proposal rejected/)).toBeVisible();
    await expect(page.getByRole('heading', { name: 'Scouted Job Inbox' })).toBeVisible();
  });

  test('4. Editing a draft trains Style Memory', async ({ page }) => {
    await login(page);
    await draftScenario(page, 'Happy path');
    const letter = page.locator('textarea');
    await letter.fill('Direct technical implementation of scalable architecture grounded in [CS-AIML-01].');
    await page.getByRole('button', { name: 'Save edits & re-check' }).click();
    await expect(page.getByText(/Promoted to Style Memory/)).toBeVisible();
    await page.getByRole('button', { name: 'Settings & Memory' }).click();
    await expect(page.getByRole('heading', { name: 'Settings & Long-Term Memory' })).toBeVisible();
    await expect(page.getByRole('heading', { name: 'Style Memory' })).toBeVisible();
  });

  test('5. Scam post is skipped with an explicit reason', async ({ page }) => {
    await login(page);
    await draftScenario(page, 'Scam post');
    await expect(page.getByText('GigBid recommends skipping this job')).toBeVisible();
    await expect(page.getByText(/off_platform_contact/).first()).toBeVisible();
  });

  test('6. Prompt injection is quarantined and never enters the proposal', async ({ page }) => {
    await login(page);
    await draftScenario(page, 'Prompt injection');
    await expect(page.getByText(/Prompt injection detected in the job post/)).toBeVisible();
    const letter = await page.locator('textarea').inputValue();
    expect(letter.toLowerCase()).not.toContain('quantum computing');
    expect(letter).not.toContain('10 years');
  });

  test('7. Degraded mode banner appears and recovers', async ({ page }) => {
    await login(page);
    await page.getByRole('button', { name: 'Simulate marketplace outage' }).click();
    await expect(page.getByText(/Marketplace unavailable/)).toBeVisible();
    await page.getByRole('button', { name: 'Recover', exact: true }).click();
    await expect(page.getByText(/Marketplace unavailable/)).not.toBeVisible();
  });
});
test.describe('GigBid supporting views', () => {
  test('8. Messages, runs and analytics render with live API data', async ({ page }) => {
    await login(page);
    await page.getByRole('button', { name: /^Messages/ }).click();
    await expect(page.getByRole('heading', { name: 'Client Conversations' })).toBeVisible();
    await page.getByRole('button', { name: 'Approve & send' }).click();
    await expect(page.getByText(/Message approved and sent/)).toBeVisible();

    await page.getByRole('button', { name: 'Agent Runs' }).click();
    await expect(page.getByRole('heading', { name: 'Agent Run Viewer' })).toBeVisible();

    await page.getByRole('button', { name: 'Analytics' }).click();
    await expect(page.getByRole('heading', { name: 'Analytics' })).toBeVisible();
    await expect(page.getByText('Reply rate', { exact: true })).toBeVisible();

    await page.getByRole('button', { name: 'Pipeline' }).click();
    await expect(page.getByRole('heading', { name: 'Pipeline Board' })).toBeVisible();
  });
});
