import { Inject, Injectable } from '@nestjs/common';
import { PrismaService } from '../../database/prisma.service';
import { AuditService } from '../audit/audit.service';
import type { AuthContext, ClientContext } from '../auth/auth.types';
import { LoginAttemptsService } from '../auth/login-attempts.service';
import { PasswordService } from '../auth/password.service';
import { MailService } from '../mail/mail.service';
import { PolicyService } from '../policy/policy.service';
import { passwordIncorrect } from './account.errors';

const EXPORT_FORMAT = 'worki-export-v1';
/** Límites para que una exportación no crezca sin control. */
const EXPORT_AUDIT_LIMIT = 1000;
const EXPORT_SESSIONS_LIMIT = 500;

@Injectable()
export class PrivacyService {
  constructor(
    @Inject(PrismaService) private readonly prisma: PrismaService,
    @Inject(PolicyService) private readonly policy: PolicyService,
    @Inject(AuditService) private readonly audit: AuditService,
    @Inject(PasswordService) private readonly passwords: PasswordService,
    @Inject(LoginAttemptsService) private readonly attempts: LoginAttemptsService,
    @Inject(MailService) private readonly mail: MailService,
  ) {}

  /**
   * Exportación de los datos de la persona (derecho de acceso). Solo incluye datos propios y
   * NUNCA hashes de contraseña, hashes de tokens ni hashes de IP.
   * Cuando existan metas, bienestar y voz (V0.2+), cada módulo debe añadir su sección aquí.
   */
  async exportData(auth: AuthContext, ctx: ClientContext) {
    const userId = this.policy.ownerId(auth);

    const user = await this.prisma.user.findUniqueOrThrow({
      where: { id: userId },
      include: {
        profile: true,
        modeAccess: true,
        consents: { orderBy: { grantedAt: 'asc' } },
        sessions: { orderBy: { createdAt: 'desc' }, take: EXPORT_SESSIONS_LIMIT },
        professionalInterest: true,
      },
    });
    const [auditLogs, privacyRequests] = await Promise.all([
      this.prisma.auditLog.findMany({
        where: { userId },
        orderBy: { createdAt: 'desc' },
        take: EXPORT_AUDIT_LIMIT,
      }),
      this.prisma.privacyRequest.findMany({ where: { userId }, orderBy: { requestedAt: 'asc' } }),
    ]);

    const data = {
      format: EXPORT_FORMAT,
      exportedAt: new Date().toISOString(),
      account: {
        id: user.id,
        email: user.email,
        emailVerified: user.emailVerifiedAt !== null,
        emailVerifiedAt: user.emailVerifiedAt?.toISOString() ?? null,
        status: user.status,
        createdAt: user.createdAt.toISOString(),
        lastLoginAt: user.lastLoginAt?.toISOString() ?? null,
      },
      profile: user.profile
        ? {
            displayName: user.profile.displayName,
            timezone: user.profile.timezone,
            locale: user.profile.locale,
            interests: user.profile.interests,
            activeMode: user.profile.activeMode,
            onboardingCompletedAt: user.profile.onboardingCompletedAt?.toISOString() ?? null,
            remindersEnabled: user.profile.remindersEnabled,
            quietHoursStart: user.profile.quietHoursStart,
            quietHoursEnd: user.profile.quietHoursEnd,
          }
        : null,
      modes: user.modeAccess.map((access) => ({
        mode: access.mode,
        grantedAt: access.grantedAt.toISOString(),
      })),
      consents: user.consents.map((consent) => ({
        type: consent.type,
        version: consent.version,
        grantedAt: consent.grantedAt.toISOString(),
        revokedAt: consent.revokedAt?.toISOString() ?? null,
      })),
      sessions: user.sessions.map((session) => ({
        platform: session.platform,
        userAgent: session.userAgent,
        createdAt: session.createdAt.toISOString(),
        lastUsedAt: session.lastUsedAt?.toISOString() ?? null,
        expiresAt: session.expiresAt.toISOString(),
        revokedAt: session.revokedAt?.toISOString() ?? null,
        revokedReason: session.revokedReason,
      })),
      professionalInterest: user.professionalInterest
        ? {
            note: user.professionalInterest.note,
            createdAt: user.professionalInterest.createdAt.toISOString(),
          }
        : null,
      securityActivity: auditLogs.map((entry) => ({
        action: entry.action,
        createdAt: entry.createdAt.toISOString(),
        metadata: entry.metadata,
      })),
      privacyRequests: privacyRequests.map((request) => ({
        type: request.type,
        status: request.status,
        requestedAt: request.requestedAt.toISOString(),
        completedAt: request.completedAt?.toISOString() ?? null,
      })),
    };

    await this.prisma.privacyRequest.create({
      data: { userId, type: 'EXPORT', status: 'COMPLETED', completedAt: new Date() },
    });
    await this.audit.record({
      action: 'privacy.export',
      userId,
      ip: ctx.ip,
      userAgent: ctx.userAgent,
    });
    return data;
  }

  /**
   * Eliminación inmediata de la cuenta (derecho de cancelación). Exige la contraseña.
   * Borra en cascada todos los datos personales; la auditoría y la solicitud de privacidad se
   * conservan anonimizadas (userId = NULL).
   */
  async deleteAccount(auth: AuthContext, password: string, ctx: ClientContext): Promise<void> {
    const userId = this.policy.ownerId(auth);
    const user = await this.prisma.user.findUniqueOrThrow({
      where: { id: userId },
      include: { profile: { select: { displayName: true } } },
    });

    await this.attempts.assertNotLocked(user, ctx);
    if (!(await this.passwords.verify(user.passwordHash, password))) {
      // Los intentos con contraseña errónea cuentan para el bloqueo.
      await this.attempts.registerFailure(userId, ctx);
      throw passwordIncorrect();
    }

    await this.audit.record({
      action: 'privacy.account_deletion',
      userId,
      ip: ctx.ip,
      userAgent: ctx.userAgent,
    });

    await this.prisma.$transaction([
      this.prisma.privacyRequest.create({
        data: { userId, type: 'DELETE', status: 'COMPLETED', completedAt: new Date() },
      }),
      this.prisma.user.delete({ where: { id: userId } }),
    ]);

    this.mail.sendAccountDeleted({ to: user.email, name: user.profile?.displayName ?? '' });
  }
}
