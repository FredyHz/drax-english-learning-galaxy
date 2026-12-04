import { Inject, Injectable } from '@nestjs/common';
import type { LoginInput, RegisterInput } from '@worki/validation';
import type { Platform, SessionDto } from '@worki/shared-types';
import { PrismaService } from '../../database/prisma.service';
import { AuditService } from '../audit/audit.service';
import { DEFAULT_TIMEZONE, LEGAL_VERSIONS } from './auth.constants';
import {
  accountDisabled,
  invalidCredentials,
  invalidRefreshToken,
  registrationFailed,
  sessionNotFound,
} from './auth.errors';
import { toAuthResponse } from './auth.mapper';
import type { UserWithModes } from './auth.mapper';
import type { AuthContext, AuthResult, ClientContext, IssuedTokens } from './auth.types';
import { EmailVerificationService } from './email-verification.service';
import { LoginAttemptsService } from './login-attempts.service';
import { PasswordService } from './password.service';
import { SessionService } from './session.service';

function isUniqueViolation(error: unknown): boolean {
  return (
    typeof error === 'object' && error !== null && (error as { code?: unknown }).code === 'P2002'
  );
}

@Injectable()
export class AuthService {
  constructor(
    @Inject(PrismaService) private readonly prisma: PrismaService,
    @Inject(PasswordService) private readonly passwords: PasswordService,
    @Inject(SessionService) private readonly sessions: SessionService,
    @Inject(AuditService) private readonly audit: AuditService,
    @Inject(EmailVerificationService) private readonly verification: EmailVerificationService,
    @Inject(LoginAttemptsService) private readonly attempts: LoginAttemptsService,
  ) {}

  async register(input: RegisterInput, ctx: ClientContext): Promise<AuthResult> {
    // Se calcula siempre el hash: la respuesta tarda lo mismo exista o no el correo.
    const passwordHash = await this.passwords.hash(input.password);

    const existing = await this.prisma.user.findUnique({
      where: { email: input.email },
      select: { id: true },
    });
    if (existing) {
      await this.audit.record({
        action: 'auth.register_rejected',
        ip: ctx.ip,
        userAgent: ctx.userAgent,
      });
      throw registrationFailed();
    }

    const user = await this.createUser(input, passwordHash);
    const tokens = await this.sessions.startSession(user.id, ctx);

    await this.audit.record({
      action: 'auth.register',
      userId: user.id,
      ip: ctx.ip,
      userAgent: ctx.userAgent,
    });

    // Correo de verificación (no bloquea el uso de la cuenta y nunca hace fallar el registro).
    await this.verification.issueAndSend({
      userId: user.id,
      email: user.email,
      displayName: input.displayName,
    });

    return this.result(user, tokens, ctx.platform);
  }

  async login(input: LoginInput, ctx: ClientContext): Promise<AuthResult> {
    const user = await this.prisma.user.findUnique({
      where: { email: input.email },
      include: { modeAccess: true },
    });

    if (!user) {
      await this.passwords.verifyDummy(input.password);
      await this.audit.record({
        action: 'auth.login_failed',
        ip: ctx.ip,
        userAgent: ctx.userAgent,
      });
      throw invalidCredentials();
    }

    await this.attempts.assertNotLocked(user, ctx);

    const passwordMatches = await this.passwords.verify(user.passwordHash, input.password);
    if (!passwordMatches) {
      await this.attempts.registerFailure(user.id, ctx);
      throw invalidCredentials();
    }

    if (user.status !== 'ACTIVE') throw accountDisabled();

    await this.prisma.user.update({
      where: { id: user.id },
      data: { failedLoginCount: 0, lockedUntil: null, lastLoginAt: new Date() },
    });

    const tokens = await this.sessions.startSession(user.id, ctx);
    await this.audit.record({
      action: 'auth.login',
      userId: user.id,
      ip: ctx.ip,
      userAgent: ctx.userAgent,
    });
    return this.result(user, tokens, ctx.platform);
  }

  async refresh(rawToken: string | undefined, ctx: ClientContext): Promise<AuthResult> {
    if (!rawToken) throw invalidRefreshToken();

    const { userId, tokens } = await this.sessions.rotate(rawToken, ctx);
    const user = await this.prisma.user.findUniqueOrThrow({
      where: { id: userId },
      include: { modeAccess: true },
    });
    return this.result(user, tokens, ctx.platform);
  }

  /** Siempre termina sin error: no revela si el token existía. */
  async logout(rawToken: string | undefined, ctx: ClientContext): Promise<void> {
    if (!rawToken) return;
    const found = await this.sessions.revokeByRefreshToken(rawToken, 'logout');
    if (found) {
      await this.audit.record({
        action: 'auth.logout',
        userId: found.userId,
        ip: ctx.ip,
        userAgent: ctx.userAgent,
      });
    }
  }

  async logoutAll(auth: AuthContext, ctx: ClientContext): Promise<void> {
    await this.sessions.revokeAllForUser(auth.userId, 'logout_all');
    await this.audit.record({
      action: 'auth.logout_all',
      userId: auth.userId,
      ip: ctx.ip,
      userAgent: ctx.userAgent,
    });
  }

  listSessions(auth: AuthContext): Promise<SessionDto[]> {
    return this.sessions.listActive(auth.userId, auth.familyId);
  }

  /** Devuelve true si la sesión revocada era la actual. */
  async revokeSession(auth: AuthContext, familyId: string, ctx: ClientContext): Promise<boolean> {
    const revoked = await this.sessions.revokeFamilyOfUser(auth.userId, familyId, 'revoked_by_user');
    if (!revoked) throw sessionNotFound();

    await this.audit.record({
      action: 'auth.session_revoked',
      userId: auth.userId,
      ip: ctx.ip,
      userAgent: ctx.userAgent,
    });
    return familyId === auth.familyId;
  }

  private async createUser(input: RegisterInput, passwordHash: string): Promise<UserWithModes> {
    try {
      return await this.prisma.user.create({
        data: {
          email: input.email,
          passwordHash,
          profile: {
            create: {
              displayName: input.displayName,
              timezone: input.timezone ?? DEFAULT_TIMEZONE,
            },
          },
          modeAccess: { create: { mode: 'PERSONAL' } },
          consents: {
            create: [
              { type: 'TERMS' as const, version: LEGAL_VERSIONS.TERMS },
              { type: 'PRIVACY_NOTICE' as const, version: LEGAL_VERSIONS.PRIVACY_NOTICE },
              ...(input.acceptMarketing
                ? [{ type: 'MARKETING_EMAILS' as const, version: LEGAL_VERSIONS.MARKETING_EMAILS }]
                : []),
            ],
          },
        },
        include: { modeAccess: true },
      });
    } catch (error) {
      // Dos registros simultáneos con el mismo correo: la restricción única decide.
      if (isUniqueViolation(error)) throw registrationFailed();
      throw error;
    }
  }

  private result(user: UserWithModes, tokens: IssuedTokens, platform: Platform): AuthResult {
    return { body: toAuthResponse(user, tokens, platform), tokens, platform };
  }
}
