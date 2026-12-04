import { Inject, Injectable } from '@nestjs/common';
import { normalizeForCommonCheck } from '@worki/validation';
import type { ChangePasswordInput } from '@worki/validation';
import { AppException } from '../../common/exceptions/app.exception';
import { PrismaService } from '../../database/prisma.service';
import { AuditService } from '../audit/audit.service';
import type { AuthContext, ClientContext } from '../auth/auth.types';
import { LoginAttemptsService } from '../auth/login-attempts.service';
import { PasswordService } from '../auth/password.service';
import { MailService } from '../mail/mail.service';
import { PolicyService } from '../policy/policy.service';
import { passwordIncorrect } from './account.errors';

@Injectable()
export class AccountSecurityService {
  constructor(
    @Inject(PrismaService) private readonly prisma: PrismaService,
    @Inject(PolicyService) private readonly policy: PolicyService,
    @Inject(AuditService) private readonly audit: AuditService,
    @Inject(PasswordService) private readonly passwords: PasswordService,
    @Inject(LoginAttemptsService) private readonly attempts: LoginAttemptsService,
    @Inject(MailService) private readonly mail: MailService,
  ) {}

  /** Cambia la contraseña y cierra las DEMÁS sesiones (la actual se conserva). */
  async changePassword(
    auth: AuthContext,
    input: ChangePasswordInput,
    ctx: ClientContext,
  ): Promise<void> {
    const userId = this.policy.ownerId(auth);
    const user = await this.prisma.user.findUniqueOrThrow({
      where: { id: userId },
      include: { profile: { select: { displayName: true } } },
    });

    await this.attempts.assertNotLocked(user, ctx);
    if (!(await this.passwords.verify(user.passwordHash, input.currentPassword))) {
      await this.attempts.registerFailure(userId, ctx);
      throw passwordIncorrect();
    }

    const localPart = user.email.split('@')[0] ?? '';
    if (
      localPart.length >= 4 &&
      normalizeForCommonCheck(input.newPassword).includes(normalizeForCommonCheck(localPart))
    ) {
      throw new AppException(400, 'VALIDATION_ERROR', 'Los datos enviados no son válidos', [
        { path: 'newPassword', message: 'La contraseña no debe contener tu correo' },
      ]);
    }

    const newHash = await this.passwords.hash(input.newPassword);
    const now = new Date();

    await this.prisma.$transaction([
      this.prisma.user.update({
        where: { id: userId },
        data: { passwordHash: newHash, failedLoginCount: 0, lockedUntil: null },
      }),
      this.prisma.session.updateMany({
        where: { userId, revokedAt: null, familyId: { not: auth.familyId } },
        data: { revokedAt: now, revokedReason: 'password_changed' },
      }),
    ]);

    await this.audit.record({
      action: 'auth.password_changed',
      userId,
      ip: ctx.ip,
      userAgent: ctx.userAgent,
    });
    this.mail.sendPasswordChanged({ to: user.email, name: user.profile?.displayName ?? '' });
  }
}
