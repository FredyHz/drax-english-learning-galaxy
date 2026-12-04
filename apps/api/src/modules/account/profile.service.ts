import { Inject, Injectable } from '@nestjs/common';
import type { AppMode, MeResponse, ProfessionalInterestDto } from '@worki/shared-types';
import type { OnboardingInput, ProfessionalInterestInput, ProfileUpdateInput } from '@worki/validation';
import { PrismaService } from '../../database/prisma.service';
import { AuditService } from '../audit/audit.service';
import type { AuthContext, ClientContext } from '../auth/auth.types';
import { PolicyService } from '../policy/policy.service';
import { modeNotAvailable } from './account.errors';
import { toMeResponse } from './me.mapper';

@Injectable()
export class ProfileService {
  constructor(
    @Inject(PrismaService) private readonly prisma: PrismaService,
    @Inject(PolicyService) private readonly policy: PolicyService,
    @Inject(AuditService) private readonly audit: AuditService,
  ) {}

  async getMe(auth: AuthContext): Promise<MeResponse> {
    const userId = this.policy.ownerId(auth);
    const user = await this.prisma.user.findUniqueOrThrow({
      where: { id: userId },
      include: { profile: true, modeAccess: true },
    });
    return toMeResponse(user);
  }

  async updateProfile(
    auth: AuthContext,
    input: ProfileUpdateInput,
    ctx: ClientContext,
  ): Promise<MeResponse> {
    const userId = this.policy.ownerId(auth);

    await this.prisma.profile.update({
      where: { userId },
      data: {
        ...(input.displayName !== undefined ? { displayName: input.displayName } : {}),
        ...(input.timezone !== undefined ? { timezone: input.timezone } : {}),
        ...(input.locale !== undefined ? { locale: input.locale } : {}),
        ...(input.interests !== undefined ? { interests: input.interests } : {}),
        ...(input.reminders !== undefined
          ? {
              remindersEnabled: input.reminders.enabled,
              quietHoursStart: input.reminders.quietHoursStart ?? null,
              quietHoursEnd: input.reminders.quietHoursEnd ?? null,
            }
          : {}),
      },
    });

    // Solo nombres de campos: nunca valores.
    await this.audit.record({
      action: 'account.profile_updated',
      userId,
      ip: ctx.ip,
      userAgent: ctx.userAgent,
      metadata: { fields: Object.keys(input).join(',') },
    });
    return this.getMe(auth);
  }

  /** Configuración inicial. Se puede repetir: actualiza los datos y conserva la primera fecha. */
  async completeOnboarding(
    auth: AuthContext,
    input: OnboardingInput,
    ctx: ClientContext,
  ): Promise<MeResponse> {
    const userId = this.policy.ownerId(auth);
    await this.assertModeEnabled(userId, input.mode);

    const profile = await this.prisma.profile.findUniqueOrThrow({
      where: { userId },
      select: { onboardingCompletedAt: true },
    });

    await this.prisma.profile.update({
      where: { userId },
      data: {
        displayName: input.displayName,
        timezone: input.timezone,
        interests: input.interests,
        activeMode: input.mode,
        remindersEnabled: input.reminders.enabled,
        quietHoursStart: input.reminders.quietHoursStart ?? null,
        quietHoursEnd: input.reminders.quietHoursEnd ?? null,
        onboardingCompletedAt: profile.onboardingCompletedAt ?? new Date(),
      },
    });

    await this.audit.record({
      action: 'account.onboarding_completed',
      userId,
      ip: ctx.ip,
      userAgent: ctx.userAgent,
    });
    return this.getMe(auth);
  }

  async setMode(auth: AuthContext, mode: AppMode, ctx: ClientContext): Promise<MeResponse> {
    const userId = this.policy.ownerId(auth);
    await this.assertModeEnabled(userId, mode);

    await this.prisma.profile.update({ where: { userId }, data: { activeMode: mode } });
    await this.audit.record({
      action: 'account.mode_changed',
      userId,
      ip: ctx.ip,
      userAgent: ctx.userAgent,
      metadata: { mode },
    });
    return this.getMe(auth);
  }

  // -------------------------------------------------- interés en WORKI Profesional

  async getProfessionalInterest(auth: AuthContext): Promise<ProfessionalInterestDto> {
    const userId = this.policy.ownerId(auth);
    const interest = await this.prisma.professionalInterest.findUnique({ where: { userId } });
    return {
      registered: interest !== null,
      note: interest?.note ?? null,
      createdAt: interest?.createdAt.toISOString() ?? null,
    };
  }

  /** Una sola vez por persona: repetirlo actualiza la nota. */
  async registerProfessionalInterest(
    auth: AuthContext,
    input: ProfessionalInterestInput,
    ctx: ClientContext,
  ): Promise<ProfessionalInterestDto> {
    const userId = this.policy.ownerId(auth);
    await this.prisma.professionalInterest.upsert({
      where: { userId },
      create: { userId, note: input.note ?? null },
      update: { note: input.note ?? null },
    });

    await this.audit.record({
      action: 'account.professional_interest_registered',
      userId,
      ip: ctx.ip,
      userAgent: ctx.userAgent,
    });
    return this.getProfessionalInterest(auth);
  }

  async removeProfessionalInterest(auth: AuthContext, ctx: ClientContext): Promise<void> {
    const userId = this.policy.ownerId(auth);
    const result = await this.prisma.professionalInterest.deleteMany({ where: { userId } });
    if (result.count > 0) {
      await this.audit.record({
        action: 'account.professional_interest_removed',
        userId,
        ip: ctx.ip,
        userAgent: ctx.userAgent,
      });
    }
  }

  private async assertModeEnabled(userId: string, mode: AppMode): Promise<void> {
    const access = await this.prisma.userModeAccess.findMany({
      where: { userId },
      select: { mode: true },
    });
    if (!this.policy.isModeEnabled(access.map((entry) => entry.mode), mode)) {
      throw modeNotAvailable();
    }
  }
}
