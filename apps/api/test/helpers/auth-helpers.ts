import { randomUUID } from 'node:crypto';
import type { NestExpressApplication } from '@nestjs/platform-express';
import request from 'supertest';
import { MAIL_PROVIDER } from '../../src/modules/mail/mail.types';
import type { MailMessage } from '../../src/modules/mail/mail.types';
import type { MemoryMailProvider } from '../../src/modules/mail/memory-mail.provider';

export type ApiResponse = request.Response;

export const STRONG = 'Caminata-Azul-Nube-47';
export const NEW_PASSWORD = 'Otra-Frase-Larga-82';

export function newEmail(): string {
  return `usuario-${randomUUID().slice(0, 8)}@example.com`;
}

export function registerBody(overrides: Record<string, unknown> = {}) {
  return {
    email: newEmail(),
    password: STRONG,
    displayName: 'Ana Pérez',
    timezone: 'America/Mexico_City',
    acceptTerms: true,
    acceptPrivacy: true,
    ...overrides,
  };
}

export function setCookies(res: ApiResponse): string[] {
  const raw = res.headers['set-cookie'] as unknown as string[] | string | undefined;
  if (!raw) return [];
  return Array.isArray(raw) ? raw : [raw];
}

export function cookieValue(res: ApiResponse, name: string): string {
  const line = setCookies(res).find((entry) => entry.startsWith(`${name}=`)) ?? '';
  return line.split(';')[0]?.slice(name.length + 1) ?? '';
}

export function sessionCookies(res: ApiResponse): string[] {
  return ['worki_at', 'worki_rt', 'worki_csrf'].map((name) => `${name}=${cookieValue(res, name)}`);
}

export async function registerWeb(
  app: NestExpressApplication,
  overrides: Record<string, unknown> = {},
) {
  const body = registerBody(overrides);
  const res = await request(app.getHttpServer())
    .post('/api/v1/auth/register')
    .send(body)
    .expect(201);
  return { res, email: body.email as string };
}

export async function registerMobile(
  app: NestExpressApplication,
  overrides: Record<string, unknown> = {},
) {
  const body = registerBody(overrides);
  const res = await request(app.getHttpServer())
    .post('/api/v1/auth/register')
    .set('X-Worki-Client', 'mobile')
    .send(body)
    .expect(201);
  const tokens = res.body.tokens as { accessToken: string; refreshToken: string };
  return { res, email: body.email as string, ...tokens };
}

/** Nueva sesión móvil de una cuenta existente. */
export async function loginMobile(
  app: NestExpressApplication,
  email: string,
  password: string = STRONG,
) {
  const res = await request(app.getHttpServer())
    .post('/api/v1/auth/login')
    .set('X-Worki-Client', 'mobile')
    .send({ email, password })
    .expect(200);
  const tokens = res.body.tokens as { accessToken: string; refreshToken: string };
  return { res, ...tokens };
}

export function bearer(token: string): [string, string] {
  return ['Authorization', `Bearer ${token}`];
}

// ---------------------------------------------------------------- correo

export function mailbox(app: NestExpressApplication): MemoryMailProvider {
  return app.get<MemoryMailProvider>(MAIL_PROVIDER, { strict: false });
}

/** Correos enviados a una dirección, opcionalmente filtrados por una parte del asunto. */
export function mailsTo(
  app: NestExpressApplication,
  email: string,
  subjectPart?: string,
): MailMessage[] {
  return mailbox(app).outbox.filter(
    (message) =>
      message.to === email && (subjectPart === undefined || message.subject.includes(subjectPart)),
  );
}

/** Extrae el token del enlace (#token=...) del texto del correo. */
export function tokenFromMail(message: MailMessage | undefined): string {
  return message?.text.match(/#token=([A-Za-z0-9_-]+)/)?.[1] ?? '';
}
