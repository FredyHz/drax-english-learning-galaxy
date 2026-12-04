import { z } from 'zod';
import { INTEREST_AREAS, LOCALES } from '@worki/shared-types';
import { displayNameSchema, timeOfDaySchema, timezoneSchema } from './primitives';

const interestsSchema = z
  .array(z.enum(INTEREST_AREAS, { error: 'Área de interés no válida' }))
  .max(INTEREST_AREAS.length, 'Demasiadas áreas seleccionadas')
  .refine((items) => new Set(items).size === items.length, {
    error: 'Hay áreas de interés repetidas',
  });

/**
 * Recordatorios. Al enviarlo, REEMPLAZA los tres valores: si se omite el horario de silencio,
 * se borra. El inicio y el fin del horario de silencio van siempre juntos.
 */
export const remindersSchema = z
  .strictObject({
    enabled: z.boolean({ error: 'Indica si quieres recibir recordatorios' }),
    quietHoursStart: timeOfDaySchema.optional(),
    quietHoursEnd: timeOfDaySchema.optional(),
  })
  .refine((r) => (r.quietHoursStart === undefined) === (r.quietHoursEnd === undefined), {
    path: ['quietHoursStart'],
    error: 'Indica el inicio y el fin del horario de silencio',
  });
export type RemindersInput = z.infer<typeof remindersSchema>;

export const profileUpdateSchema = z
  .strictObject({
    displayName: displayNameSchema.optional(),
    timezone: timezoneSchema.optional(),
    locale: z.enum(LOCALES).optional(),
    interests: interestsSchema.optional(),
    reminders: remindersSchema.optional(),
  })
  .refine((data) => Object.values(data).some((value) => value !== undefined), {
    error: 'No hay cambios que guardar',
  });
export type ProfileUpdateInput = z.infer<typeof profileUpdateSchema>;

/** Configuración inicial. En V0.1 solo se puede activar WORKI Personal. */
export const onboardingSchema = z.strictObject({
  displayName: displayNameSchema,
  timezone: timezoneSchema,
  interests: interestsSchema.refine((items) => items.length >= 1, {
    error: 'Elige al menos un área de interés',
  }),
  mode: z.literal('PERSONAL', { error: 'Por ahora solo WORKI Personal está disponible' }),
  reminders: remindersSchema,
});
export type OnboardingInput = z.infer<typeof onboardingSchema>;
