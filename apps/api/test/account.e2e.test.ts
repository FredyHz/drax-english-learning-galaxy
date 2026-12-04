import { randomUUID } from 'node:crypto';
import request from 'supertest';
import { afterAll, afterEach, beforeEach, describe, expect, it } from 'vitest';
import {
  NEW_PASSWORD,
  STRONG,
  bearer,
  cookieValue,
  loginMobile,
  mailsTo,
  registerMobile,
  registerWeb,
  sessionCookies,
  setCookies,
} from './helpers/auth-helpers';
import { closeTestApps, createTestApp } from './helpers/create-test-app';
import { createTestClient, resetDatabase } from './helpers/test-db';

const prisma = createTestClient();

beforeEach(async () => {
  await resetDatabase(prisma);
});

afterEach(async () => {
  await closeTestApps();
});

afterAll(async () => {
  await prisma.$disconnect();
});

const ONBOARDING = {
  displayName: 'Ana P.',
  timezone: 'America/Monterrey',
  interests: ['HABITS', 'LEARNING'],
  mode: 'PERSONAL',
  reminders: { enabled: true, quietHoursStart: '22:00', quietHoursEnd: '07:00' },
};

// ----------------------------------------------------------------- acceso

describe('acceso a /me', () => {
  it('todos los endpoints de cuenta exigen sesión', async () => {
    const app = await createTestApp();
    const server = app.getHttpServer();
    const routes: [string, string][] = [
      ['get', '/api/v1/me'],
      ['patch', '/api/v1/me'],
      ['post', '/api/v1/me/onboarding'],
      ['put', '/api/v1/me/mode'],
      ['get', '/api/v1/me/professional-interest'],
      ['post', '/api/v1/me/professional-interest'],
      ['delete', '/api/v1/me/professional-interest'],
      ['get', '/api/v1/me/consents'],
      ['post', '/api/v1/me/consents'],
      ['delete', '/api/v1/me/consents/VOICE_PROCESSING'],
      ['get', '/api/v1/me/export'],
      ['post', '/api/v1/me/password'],
      ['delete', '/api/v1/me'],
    ];
    for (const [method, path] of routes) {
      const res = await (request(server) as unknown as Record<string, (p: string) => request.Test>)[
        method
      ]!(path);
      expect(res.status, `${method.toUpperCase()} ${path}`).toBe(401);
    }
  });
});

// ------------------------------------------------------------------ perfil

describe('perfil', () => {
  it('GET /me devuelve cuenta, perfil y modalidades, sin datos secretos', async () => {
    const app = await createTestApp();
    const { email, accessToken } = await registerMobile(app);

    const res = await request(app.getHttpServer())
      .get('/api/v1/me')
      .set(...bearer(accessToken))
      .expect(200);

    expect(res.body.user.email).toBe(email);
    expect(res.body.modes).toEqual(['PERSONAL']);
    expect(res.body.profile).toMatchObject({
      displayName: 'Ana Pérez',
      timezone: 'America/Mexico_City',
      locale: 'es-MX',
      interests: [],
      activeMode: null,
      onboardingCompletedAt: null,
      remindersEnabled: false,
      quietHoursStart: null,
      quietHoursEnd: null,
    });
    expect(JSON.stringify(res.body)).not.toMatch(/passwordHash|argon2|failedLoginCount/);
  });

  it('PATCH /me cambia solo los campos enviados y audita los nombres de campo', async () => {
    const app = await createTestApp();
    const { accessToken } = await registerMobile(app);

    const res = await request(app.getHttpServer())
      .patch('/api/v1/me')
      .set(...bearer(accessToken))
      .send({ displayName: 'Ana Lucía', interests: ['READING'] })
      .expect(200);

    expect(res.body.profile.displayName).toBe('Ana Lucía');
    expect(res.body.profile.interests).toEqual(['READING']);
    expect(res.body.profile.timezone).toBe('America/Mexico_City');

    const audit = await prisma.auditLog.findMany({ where: { action: 'account.profile_updated' } });
    expect(audit).toHaveLength(1);
    expect(JSON.stringify(audit)).not.toContain('Ana Lucía');
  });

  it('PATCH /me actualiza y limpia los recordatorios', async () => {
    const app = await createTestApp();
    const { accessToken } = await registerMobile(app);
    const server = app.getHttpServer();

    const withQuiet = await request(server)
      .patch('/api/v1/me')
      .set(...bearer(accessToken))
      .send({ reminders: { enabled: true, quietHoursStart: '23:00', quietHoursEnd: '06:30' } })
      .expect(200);
    expect(withQuiet.body.profile).toMatchObject({
      remindersEnabled: true,
      quietHoursStart: '23:00',
      quietHoursEnd: '06:30',
    });

    const cleared = await request(server)
      .patch('/api/v1/me')
      .set(...bearer(accessToken))
      .send({ reminders: { enabled: false } })
      .expect(200);
    expect(cleared.body.profile).toMatchObject({
      remindersEnabled: false,
      quietHoursStart: null,
      quietHoursEnd: null,
    });
  });

  it('PATCH /me rechaza datos inválidos y campos ajenos (protección contra asignación masiva)', async () => {
    const app = await createTestApp();
    const { accessToken } = await registerMobile(app);
    const server = app.getHttpServer();
    const patch = (body: object) =>
      request(server)
        .patch('/api/v1/me')
        .set(...bearer(accessToken))
        .send(body);

    expect((await patch({})).status).toBe(400);
    expect((await patch({ timezone: 'Mi/Zona_Falsa' })).status).toBe(400);
    expect((await patch({ reminders: { enabled: true, quietHoursStart: '22:00' } })).status).toBe(
      400,
    );
    // No se puede tocar el correo, el estado, el id ni el usuario dueño.
    for (const forbidden of [
      { email: 'otro@example.com' },
      { status: 'SUSPENDED' },
      { userId: randomUUID() },
      { activeMode: 'PROFESSIONAL' },
    ]) {
      const res = await patch({ displayName: 'Ana', ...forbidden });
      expect(res.status).toBe(400);
      expect(res.body.code).toBe('VALIDATION_ERROR');
    }
  });

  it('desde el navegador, PATCH /me exige el token CSRF', async () => {
    const app = await createTestApp();
    const { res } = await registerWeb(app);
    const server = app.getHttpServer();

    await request(server)
      .patch('/api/v1/me')
      .set('Cookie', sessionCookies(res))
      .send({ displayName: 'Nombre Nuevo' })
      .expect(403);

    await request(server)
      .patch('/api/v1/me')
      .set('Cookie', sessionCookies(res))
      .set('X-CSRF-Token', cookieValue(res, 'worki_csrf'))
      .send({ displayName: 'Nombre Nuevo' })
      .expect(200);
  });
});

// -------------------------------------------------------------- onboarding

describe('onboarding', () => {
  it('guarda la configuración inicial, fija la modalidad y registra la fecha', async () => {
    const app = await createTestApp();
    const { accessToken } = await registerMobile(app);

    const res = await request(app.getHttpServer())
      .post('/api/v1/me/onboarding')
      .set(...bearer(accessToken))
      .send(ONBOARDING)
      .expect(200);

    expect(res.body.profile).toMatchObject({
      displayName: 'Ana P.',
      timezone: 'America/Monterrey',
      interests: ['HABITS', 'LEARNING'],
      activeMode: 'PERSONAL',
      remindersEnabled: true,
      quietHoursStart: '22:00',
      quietHoursEnd: '07:00',
    });
    expect(res.body.profile.onboardingCompletedAt).not.toBeNull();
  });

  it('se puede repetir: actualiza los datos y conserva la primera fecha', async () => {
    const app = await createTestApp();
    const { accessToken } = await registerMobile(app);
    const server = app.getHttpServer();

    const first = await request(server)
      .post('/api/v1/me/onboarding')
      .set(...bearer(accessToken))
      .send(ONBOARDING)
      .expect(200);
    const second = await request(server)
      .post('/api/v1/me/onboarding')
      .set(...bearer(accessToken))
      .send({ ...ONBOARDING, interests: ['EXERCISE'] })
      .expect(200);

    expect(second.body.profile.interests).toEqual(['EXERCISE']);
    expect(second.body.profile.onboardingCompletedAt).toBe(
      first.body.profile.onboardingCompletedAt,
    );
  });

  it('rechaza WORKI Profesional, intereses vacíos y datos incompletos', async () => {
    const app = await createTestApp();
    const { accessToken } = await registerMobile(app);
    const post = (body: object) =>
      request(app.getHttpServer())
        .post('/api/v1/me/onboarding')
        .set(...bearer(accessToken))
        .send(body);

    expect((await post({ ...ONBOARDING, mode: 'PROFESSIONAL' })).status).toBe(400);
    expect((await post({ ...ONBOARDING, interests: [] })).status).toBe(400);
    expect((await post({ displayName: 'Ana' })).status).toBe(400);
  });
});

// ---------------------------------------------------------------- modalidad

describe('modalidad activa', () => {
  it('permite PERSONAL y niega PROFESSIONAL mientras no esté habilitada', async () => {
    const app = await createTestApp();
    const { accessToken } = await registerMobile(app);
    const server = app.getHttpServer();

    const personal = await request(server)
      .put('/api/v1/me/mode')
      .set(...bearer(accessToken))
      .send({ mode: 'PERSONAL' })
      .expect(200);
    expect(personal.body.profile.activeMode).toBe('PERSONAL');

    const professional = await request(server)
      .put('/api/v1/me/mode')
      .set(...bearer(accessToken))
      .send({ mode: 'PROFESSIONAL' })
      .expect(403);
    expect(professional.body.code).toBe('MODE_NOT_AVAILABLE');
  });

  it('cuando una modalidad se habilita para la cuenta, se puede activar', async () => {
    const app = await createTestApp();
    const { email, accessToken } = await registerMobile(app);
    const user = await prisma.user.findUniqueOrThrow({ where: { email } });
    await prisma.userModeAccess.create({ data: { userId: user.id, mode: 'PROFESSIONAL' } });

    const res = await request(app.getHttpServer())
      .put('/api/v1/me/mode')
      .set(...bearer(accessToken))
      .send({ mode: 'PROFESSIONAL' })
      .expect(200);
    expect(res.body.profile.activeMode).toBe('PROFESSIONAL');
    expect(res.body.modes.sort()).toEqual(['PERSONAL', 'PROFESSIONAL']);
  });

  it('rechaza modalidades inexistentes', async () => {
    const app = await createTestApp();
    const { accessToken } = await registerMobile(app);
    await request(app.getHttpServer())
      .put('/api/v1/me/mode')
      .set(...bearer(accessToken))
      .send({ mode: 'ADMIN' })
      .expect(400);
  });
});

// ---------------------------------------------------- interés profesional

describe('interés en WORKI Profesional', () => {
  it('se registra una sola vez por persona, se actualiza y se retira', async () => {
    const app = await createTestApp();
    const { accessToken } = await registerMobile(app);
    const server = app.getHttpServer();
    const auth = bearer(accessToken);

    const before = await request(server).get('/api/v1/me/professional-interest').set(...auth).expect(200);
    expect(before.body).toEqual({ registered: false, note: null, createdAt: null });

    const created = await request(server)
      .post('/api/v1/me/professional-interest')
      .set(...auth)
      .send({ note: 'Somos un equipo de 12 personas' })
      .expect(200);
    expect(created.body.registered).toBe(true);
    expect(created.body.note).toBe('Somos un equipo de 12 personas');

    const updated = await request(server)
      .post('/api/v1/me/professional-interest')
      .set(...auth)
      .send({ note: 'Ahora somos 15' })
      .expect(200);
    expect(updated.body.note).toBe('Ahora somos 15');
    expect(updated.body.createdAt).toBe(created.body.createdAt);
    expect(await prisma.professionalInterest.count()).toBe(1);

    await request(server).delete('/api/v1/me/professional-interest').set(...auth).expect(204);
    await request(server).delete('/api/v1/me/professional-interest').set(...auth).expect(204);
    const after = await request(server).get('/api/v1/me/professional-interest').set(...auth).expect(200);
    expect(after.body.registered).toBe(false);
  });
});

// ---------------------------------------------------------- consentimientos

describe('consentimientos', () => {
  it('lista todos los tipos con su estado vigente', async () => {
    const app = await createTestApp();
    const { accessToken } = await registerMobile(app);

    const res = await request(app.getHttpServer())
      .get('/api/v1/me/consents')
      .set(...bearer(accessToken))
      .expect(200);

    const byType = Object.fromEntries(
      (res.body as { type: string; granted: boolean; required: boolean }[]).map((c) => [c.type, c]),
    );
    expect(Object.keys(byType)).toHaveLength(6);
    expect(byType.TERMS).toMatchObject({ granted: true, required: true });
    expect(byType.PRIVACY_NOTICE).toMatchObject({ granted: true, required: true });
    expect(byType.MARKETING_EMAILS).toMatchObject({ granted: false, required: false });
    expect(byType.VOICE_PROCESSING).toMatchObject({ granted: false, required: false });
  });

  it('refleja el consentimiento de marketing dado al registrarse', async () => {
    const app = await createTestApp();
    const { accessToken } = await registerMobile(app, { acceptMarketing: true });

    const res = await request(app.getHttpServer())
      .get('/api/v1/me/consents')
      .set(...bearer(accessToken))
      .expect(200);
    const marketing = (res.body as { type: string; granted: boolean }[]).find(
      (c) => c.type === 'MARKETING_EMAILS',
    );
    expect(marketing?.granted).toBe(true);
  });

  it('otorga, es idempotente, versiona y retira conservando el historial', async () => {
    const app = await createTestApp();
    const { email, accessToken } = await registerMobile(app);
    const server = app.getHttpServer();
    const auth = bearer(accessToken);
    const grant = (version: string) =>
      request(server)
        .post('/api/v1/me/consents')
        .set(...auth)
        .send({ type: 'VOICE_PROCESSING', version });
    const rowCount = () => prisma.consent.count({ where: { user: { email }, type: 'VOICE_PROCESSING' } });

    const first = await grant('2026-11-borrador');
    expect(first.status).toBe(200);
    expect(first.body).toMatchObject({ type: 'VOICE_PROCESSING', granted: true });
    expect(await rowCount()).toBe(1);

    await grant('2026-11-borrador');
    expect(await rowCount()).toBe(1);

    await grant('2027-01');
    expect(await rowCount()).toBe(2);

    const revoked = await request(server)
      .delete('/api/v1/me/consents/VOICE_PROCESSING')
      .set(...auth)
      .expect(200);
    expect(revoked.body).toMatchObject({ granted: false });
    expect(revoked.body.revokedAt).not.toBeNull();
    expect(await rowCount()).toBe(2);

    const audit = await prisma.auditLog.findMany({
      where: { action: { in: ['privacy.consent_granted', 'privacy.consent_revoked'] } },
    });
    expect(audit.length).toBeGreaterThanOrEqual(3);
  });

  it('los consentimientos obligatorios no se pueden retirar', async () => {
    const app = await createTestApp();
    const { accessToken } = await registerMobile(app);

    for (const type of ['TERMS', 'PRIVACY_NOTICE']) {
      const res = await request(app.getHttpServer())
        .delete(`/api/v1/me/consents/${type}`)
        .set(...bearer(accessToken))
        .expect(409);
      expect(res.body.code).toBe('CONSENT_REQUIRED');
    }
    const still = await prisma.consent.count({ where: { type: 'TERMS', revokedAt: null } });
    expect(still).toBe(1);
  });

  it('rechaza tipos de consentimiento inexistentes', async () => {
    const app = await createTestApp();
    const { accessToken } = await registerMobile(app);
    await request(app.getHttpServer())
      .delete('/api/v1/me/consents/INVENTADO')
      .set(...bearer(accessToken))
      .expect(400);
    await request(app.getHttpServer())
      .post('/api/v1/me/consents')
      .set(...bearer(accessToken))
      .send({ type: 'INVENTADO', version: '1' })
      .expect(400);
  });
});

// ----------------------------------------------------------- exportación

describe('exportación de datos', () => {
  it('entrega solo los datos propios, sin secretos, y deja constancia', async () => {
    const app = await createTestApp();
    const server = app.getHttpServer();
    const ana = await registerMobile(app, { displayName: 'Ana Exportadora' });
    const luis = await registerMobile(app, { displayName: 'Luis Ajeno' });

    const res = await request(server)
      .get('/api/v1/me/export')
      .set(...bearer(ana.accessToken))
      .expect(200);

    expect(res.headers['content-disposition']).toMatch(
      /^attachment; filename="worki-export-\d{4}-\d{2}-\d{2}\.json"$/,
    );
    expect(res.headers['cache-control']).toBe('no-store');

    const data = res.body;
    expect(data.format).toBe('worki-export-v1');
    expect(data.account.email).toBe(ana.email);
    expect(data.profile.displayName).toBe('Ana Exportadora');
    expect(data.modes).toHaveLength(1);
    expect(data.consents.map((c: { type: string }) => c.type).sort()).toEqual([
      'PRIVACY_NOTICE',
      'TERMS',
    ]);
    expect(data.sessions).toHaveLength(1);
    expect(Array.isArray(data.securityActivity)).toBe(true);

    // Nada de otra persona.
    const text = JSON.stringify(data);
    expect(text).not.toContain(luis.email);
    expect(text).not.toContain('Luis Ajeno');

    // Nada secreto.
    expect(text).not.toMatch(/argon2|passwordHash|refreshTokenHash|tokenHash|ipHash/);
    expect(text).not.toContain(ana.refreshToken);
    expect(text).not.toContain(ana.accessToken);

    const requests = await prisma.privacyRequest.findMany({ where: { type: 'EXPORT' } });
    expect(requests).toHaveLength(1);
    expect(requests[0]?.status).toBe('COMPLETED');
    const audit = await prisma.auditLog.findMany({ where: { action: 'privacy.export' } });
    expect(audit).toHaveLength(1);
  });

  it('limita las exportaciones a 3 por hora', async () => {
    const app = await createTestApp();
    const { accessToken } = await registerMobile(app);
    const server = app.getHttpServer();
    for (let i = 0; i < 3; i++) {
      await request(server).get('/api/v1/me/export').set(...bearer(accessToken)).expect(200);
    }
    const res = await request(server).get('/api/v1/me/export').set(...bearer(accessToken)).expect(429);
    expect(res.body.code).toBe('TOO_MANY_REQUESTS');
  });
});

// ---------------------------------------------------------- eliminar cuenta

describe('eliminar la cuenta', () => {
  it('una contraseña incorrecta no borra nada y cuenta como intento fallido', async () => {
    const app = await createTestApp();
    const { email, accessToken } = await registerMobile(app);

    const res = await request(app.getHttpServer())
      .delete('/api/v1/me')
      .set(...bearer(accessToken))
      .send({ password: 'contraseña-equivocada' })
      .expect(403);
    expect(res.body.code).toBe('PASSWORD_INCORRECT');

    const user = await prisma.user.findUniqueOrThrow({ where: { email } });
    expect(user.failedLoginCount).toBe(1);
    expect(await prisma.profile.count()).toBe(1);
  });

  it('los fallos al eliminar bloquean la cuenta como en el inicio de sesión', async () => {
    const app = await createTestApp();
    const { email, accessToken } = await registerMobile(app);
    const server = app.getHttpServer();
    await prisma.user.update({ where: { email }, data: { failedLoginCount: 4 } });

    await request(server)
      .delete('/api/v1/me')
      .set(...bearer(accessToken))
      .send({ password: 'contraseña-equivocada' })
      .expect(403);

    const locked = await request(server)
      .delete('/api/v1/me')
      .set(...bearer(accessToken))
      .send({ password: STRONG })
      .expect(429);
    expect(locked.body.code).toBe('ACCOUNT_TEMPORARILY_LOCKED');
    expect(await prisma.user.count({ where: { email } })).toBe(1);
  });

  it('con la contraseña correcta borra TODO en cascada, anonimiza la auditoría y avisa por correo', async () => {
    const app = await createTestApp();
    const server = app.getHttpServer();
    const ana = await registerMobile(app);
    const luis = await registerMobile(app);
    const anaUser = await prisma.user.findUniqueOrThrow({ where: { email: ana.email } });
    await request(server)
      .post('/api/v1/me/professional-interest')
      .set(...bearer(ana.accessToken))
      .send({ note: 'prueba' })
      .expect(200);

    await request(server)
      .delete('/api/v1/me')
      .set(...bearer(ana.accessToken))
      .send({ password: STRONG })
      .expect(204);

    // Todo lo de Ana desaparece...
    expect(await prisma.user.count({ where: { id: anaUser.id } })).toBe(0);
    expect(await prisma.profile.count({ where: { userId: anaUser.id } })).toBe(0);
    expect(await prisma.session.count({ where: { userId: anaUser.id } })).toBe(0);
    expect(await prisma.consent.count({ where: { userId: anaUser.id } })).toBe(0);
    expect(await prisma.userModeAccess.count({ where: { userId: anaUser.id } })).toBe(0);
    expect(await prisma.emailVerificationToken.count({ where: { userId: anaUser.id } })).toBe(0);
    expect(await prisma.professionalInterest.count({ where: { userId: anaUser.id } })).toBe(0);

    // ...pero la auditoría y la solicitud se conservan sin vínculo con ella.
    const audit = await prisma.auditLog.findMany({ where: { action: 'privacy.account_deletion' } });
    expect(audit).toHaveLength(1);
    expect(audit[0]?.userId).toBeNull();
    const requests = await prisma.privacyRequest.findMany({ where: { type: 'DELETE' } });
    expect(requests).toHaveLength(1);
    expect(requests[0]).toMatchObject({ userId: null, status: 'COMPLETED' });

    // Ya no puede entrar ni usar sus tokens.
    await request(server).post('/api/v1/auth/login').send({ email: ana.email, password: STRONG }).expect(401);
    await request(server).get('/api/v1/me').set(...bearer(ana.accessToken)).expect(401);

    // Aviso por correo.
    expect(mailsTo(app, ana.email, 'eliminada')).toHaveLength(1);

    // Luis sigue intacto.
    await request(server).get('/api/v1/me').set(...bearer(luis.accessToken)).expect(200);
  });

  it('desde el navegador exige CSRF y limpia las cookies', async () => {
    const app = await createTestApp();
    const server = app.getHttpServer();
    const { res } = await registerWeb(app);

    await request(server)
      .delete('/api/v1/me')
      .set('Cookie', sessionCookies(res))
      .send({ password: STRONG })
      .expect(403);

    const out = await request(server)
      .delete('/api/v1/me')
      .set('Cookie', sessionCookies(res))
      .set('X-CSRF-Token', cookieValue(res, 'worki_csrf'))
      .send({ password: STRONG })
      .expect(204);
    expect(setCookies(out).some((line) => line.startsWith('worki_at=;'))).toBe(true);
    expect(await prisma.user.count()).toBe(0);
  });
});

// --------------------------------------------------------- cambiar contraseña

describe('cambiar la contraseña', () => {
  it('conserva la sesión actual, cierra las demás y avisa por correo', async () => {
    const app = await createTestApp();
    const server = app.getHttpServer();
    const current = await registerMobile(app);
    const other = await loginMobile(app, current.email);

    await request(server)
      .post('/api/v1/me/password')
      .set(...bearer(current.accessToken))
      .send({ currentPassword: STRONG, newPassword: NEW_PASSWORD })
      .expect(204);

    await request(server).get('/api/v1/me').set(...bearer(current.accessToken)).expect(200);
    await request(server).get('/api/v1/me').set(...bearer(other.accessToken)).expect(401);

    await request(server)
      .post('/api/v1/auth/login')
      .send({ email: current.email, password: NEW_PASSWORD })
      .expect(200);
    await request(server)
      .post('/api/v1/auth/login')
      .send({ email: current.email, password: STRONG })
      .expect(401);

    expect(mailsTo(app, current.email, 'cambiada')).toHaveLength(1);
    const audit = await prisma.auditLog.findMany({ where: { action: 'auth.password_changed' } });
    expect(audit).toHaveLength(1);
  });

  it('una contraseña actual incorrecta no cambia nada y cuenta como intento fallido', async () => {
    const app = await createTestApp();
    const { email, accessToken } = await registerMobile(app);

    const res = await request(app.getHttpServer())
      .post('/api/v1/me/password')
      .set(...bearer(accessToken))
      .send({ currentPassword: 'no-es-la-actual', newPassword: NEW_PASSWORD })
      .expect(403);
    expect(res.body.code).toBe('PASSWORD_INCORRECT');

    const user = await prisma.user.findUniqueOrThrow({ where: { email } });
    expect(user.failedLoginCount).toBe(1);
    await request(app.getHttpServer())
      .post('/api/v1/auth/login')
      .send({ email, password: STRONG })
      .expect(200);
  });

  it('rechaza contraseñas nuevas débiles, iguales a la actual o que contienen el correo', async () => {
    const app = await createTestApp();
    const { email, accessToken } = await registerMobile(app);
    const post = (newPassword: string) =>
      request(app.getHttpServer())
        .post('/api/v1/me/password')
        .set(...bearer(accessToken))
        .send({ currentPassword: STRONG, newPassword });

    expect((await post('1234567890')).status).toBe(400);
    expect((await post(STRONG)).status).toBe(400);

    const localPart = email.split('@')[0];
    const withEmail = await post(`${localPart}-Frase-Larga-82`);
    expect(withEmail.status).toBe(400);
    expect(withEmail.body.code).toBe('VALIDATION_ERROR');
  });
});
