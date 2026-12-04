---
title: "Rehearse a workshop registration form with Playwright"
slug: "rehearse-registration-form-with-playwright"
author: "Zuch Huang"
authorId: "zuch-huang"
date: "2026-12-04"
lastModified: "2026-12-04"
description: "Build a small browser test for a community event form using a fictional attendee and a fake booking service."
excerpt: "Make a browser test pass when a workshop booking is confirmed, then prove it catches a missing confirmation."
category: "Practical Guides"
tags: ["Projects", "Testing", "Playwright"]
featured: false
draft: false
image: ""
imageAlt: ""
seoTitle: "Rehearse a workshop registration form with Playwright | Platform Explorers"
seoDescription: "A hands-on exercise for testing a workshop registration form, verifying the request and the visible confirmation with fake data."
---

Imagine a team building its first workshop signup form. One person handles the booking request and another builds the screen an attendee sees. The service can accept a booking while the confirmation disappears from the page. The attendee may submit again because the screen gives them no answer.

I built a two-run rehearsal for that handoff. It checks that a fake service accepted exactly one booking, then checks the confirmation an attendee sees. In the second run, a switch hides the confirmation even though the response is still successful. Both runs use one fictional attendee and take place entirely inside a disposable browser context.

## Make a booking without an event database

Install Node.js and Google Chrome on your machine. Create a new folder and install Playwright there. Save the JavaScript below as `rehearse.cjs`. [Playwright installation guide](https://playwright.dev/docs/intro)

```sh
npm init -y
npm install --save-exact playwright@1.65.2
```

The script serves the form and the fake booking response through Playwright. It uses the reserved `.test` domain and blocks requests it did not explicitly set up. The button is exercised through the interface, so the form still has to turn an attendee action into the expected request. [Playwright network mocking guide](https://playwright.dev/docs/mock)

```js
const assert = require('node:assert/strict');
const { chromium, expect } = require('playwright/test');

const origin = 'https://registration-rehearsal.test';
const hideConfirmation = process.argv.includes('--hide-confirmation');

const html = `<!doctype html>
<meta charset="utf-8">
<title>Registration rehearsal</title>
<h1>Community workshop rehearsal</h1>
<form id="registration">
  <label for="attendee">Attendee name</label>
  <input id="attendee" required>
  <button>Reserve a place</button>
</form>
<p role="status"></p>
<script>
  const form = document.querySelector('#registration');
  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    const name = form.querySelector('#attendee').value;
    const response = await fetch('/registrations', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name }),
    });
    if (response.ok && !${hideConfirmation}) {
      document.querySelector('[role="status"]').textContent = 'Registration confirmed';
    }
  });
</script>`;

async function main() {
  const endpoint = process.env.BROWSER_CDP_URL;
  const browser = endpoint
    ? await chromium.connectOverCDP(endpoint, { timeout: 15000 })
    : await chromium.launch({ channel: 'chrome', headless: true });
  try {
    const context = await browser.newContext({ serviceWorkers: 'block' });
    try {
      const received = [];
      await context.route('**/*', async (route) => {
        const request = route.request();
        if (request.url() === origin + '/' && request.method() === 'GET') {
          return route.fulfill({ contentType: 'text/html', body: html });
        }
        if (request.url() === origin + '/registrations' && request.method() === 'POST') {
          received.push(request.postDataJSON());
          return route.fulfill({ status: 201, json: { booked: true } });
        }
        return route.abort();
      });

      const page = await context.newPage();
      await page.goto(origin + '/');
      await page.getByLabel('Attendee name').fill('Example Attendee');
      const [response] = await Promise.all([
        page.waitForResponse(origin + '/registrations'),
        page.getByRole('button', { name: 'Reserve a place' }).click(),
      ]);
      assert.equal(response.status(), 201);
      assert.deepEqual(received, [{ name: 'Example Attendee' }]);
      console.log('The fake service accepted exactly one booking.');

      try {
        await expect(page.getByRole('status')).toHaveText('Registration confirmed', { timeout: 3000 });
      } catch {
        throw new Error('The page did not show the registration confirmation.');
      }
      console.log('The attendee can see the confirmation.');
    } finally {
      await context.close();
    }
  } finally {
    await browser.close();
  }
}

main().catch((error) => {
  if (error.message === 'The page did not show the registration confirmation.') {
    console.error(error.message);
  } else {
    console.error('The rehearsal could not complete.');
  }
  process.exitCode = 1;
});
```

## Make the test fail on purpose

```sh
node rehearse.cjs
node rehearse.cjs --hide-confirmation
```

In the first run, you should see two messages. The fake service accepted exactly one booking, and the attendee can see the confirmation.

In the second run, the fake service still accepts the booking with HTTP 201 and receives the same data. The second check fails with “The page did not show the registration confirmation.” An exit code of 1 is the expected result. If both runs pass, the test is missing the behavior you set out to verify.

I ran both cases in a local Chrome and in an isolated hosted Chrome with outbound networking blocked. I work on Cloudbrowser, which supplied the hosted test browser. The same script can attach to an existing Chrome if you pass its browser-level CDP endpoint in the `BROWSER_CDP_URL` environment variable. Keep a credential-bearing endpoint in your environment or secret store. [Cloudbrowser connection guide](https://cloudbrowser.tv/docs/connections)

## Use the exercise with a teammate

Ask one person to explain the booking contract and the other to write the browser check. Compare the exact behavior each side promises. You can split this exercise into two work items, then bring the team together to demonstrate one passing run and one intentional failure.

For your own form, pick one message a user needs to see after taking an action. Keep the fake service's result stable while changing that message in the test. Once the check reliably catches the missing message, you can run a second exercise against a staging environment with test records to cover the real service and its storage. Share the two outputs with a mentor and explain what each proves.
