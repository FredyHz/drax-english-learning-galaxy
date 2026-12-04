import { describe, expect, it } from 'vitest';
import {
  consentTypeSchema,
  profileUpdateSchema,
  remindersSchema,
  setModeSchema,
} from './index';

describe('setModeSchema', () => {
  it('acepta las modalidades existentes y rechaza otras', () => {
    expect(setModeSchema.safeParse({ mode: 'PERSONAL' }).success).toBe(true);
    expect(setModeSchema.safeParse({ mode: 'PROFESSIONAL' }).success).toBe(true);
    expect(setModeSchema.safeParse({ mode: 'ADMIN' }).success).toBe(false);
    expect(setModeSchema.safeParse({}).success).toBe(false);
  });
});

describe('consentTypeSchema', () => {
  it('valida los tipos de consentimiento', () => {
    expect(consentTypeSchema.safeParse('VOICE_PROCESSING').success).toBe(true);
    expect(consentTypeSchema.safeParse('INVENTADO').success).toBe(false);
  });
});

describe('remindersSchema', () => {
  it('acepta recordatorios con o sin horario de silencio completo', () => {
    expect(remindersSchema.safeParse({ enabled: false }).success).toBe(true);
    expect(
      remindersSchema.safeParse({ enabled: true, quietHoursStart: '22:00', quietHoursEnd: '07:00' })
        .success,
    ).toBe(true);
  });

  it('rechaza un horario de silencio incompleto', () => {
    expect(remindersSchema.safeParse({ enabled: true, quietHoursEnd: '07:00' }).success).toBe(false);
  });
});

describe('profileUpdateSchema con recordatorios', () => {
  it('acepta solo recordatorios como cambio', () => {
    expect(profileUpdateSchema.safeParse({ reminders: { enabled: true } }).success).toBe(true);
  });

  it('rechaza campos que no son del perfil (por ejemplo, un id de usuario)', () => {
    expect(
      profileUpdateSchema.safeParse({ displayName: 'Ana', userId: 'otro-usuario' }).success,
    ).toBe(false);
  });
});
