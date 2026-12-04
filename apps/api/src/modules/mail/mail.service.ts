import { Inject, Injectable, Logger } from '@nestjs/common';
import { ENV } from '../../config/config.module';
import type { Env } from '../../config/env';
import { MAIL_PROVIDER } from './mail.types';
import type { MailProvider } from './mail.types';
import {
  buildAccountDeletedEmail,
  buildPasswordChangedEmail,
  buildPasswordResetEmail,
  buildVerificationEmail,
} from './mail.templates';
import type { MailContent } from './mail.templates';

/**
 * Envía los correos de cuenta EN SEGUNDO PLANO: la respuesta al usuario no espera al servidor SMTP
 * y un fallo de correo nunca rompe la operación (se registra sin destinatario ni contenido).
 */
@Injectable()
export class MailService {
  private readonly logger = new Logger(MailService.name);

  constructor(
    @Inject(MAIL_PROVIDER) private readonly provider: MailProvider,
    @Inject(ENV) private readonly env: Env,
  ) {}

  sendVerification(input: { to: string; name: string; token: string; validity: string }): void {
    this.dispatch(
      'verification',
      input.to,
      buildVerificationEmail({
        name: input.name,
        link: this.link('/verificar-correo', input.token),
        validity: input.validity,
      }),
    );
  }

  sendPasswordReset(input: { to: string; name: string; token: string; validity: string }): void {
    this.dispatch(
      'password-reset',
      input.to,
      buildPasswordResetEmail({
        name: input.name,
        link: this.link('/restablecer-contrasena', input.token),
        validity: input.validity,
      }),
    );
  }

  sendPasswordChanged(input: { to: string; name: string }): void {
    this.dispatch('password-changed', input.to, buildPasswordChangedEmail({ name: input.name }));
  }

  sendAccountDeleted(input: { to: string; name: string }): void {
    this.dispatch('account-deleted', input.to, buildAccountDeletedEmail({ name: input.name }));
  }

  /** El token va en el fragmento (#): el navegador no lo envía al servidor ni en cabeceras Referer. */
  private link(path: string, token: string): string {
    return `${new URL(this.env.WEB_URL).origin}${path}#token=${token}`;
  }

  private dispatch(template: string, to: string, content: MailContent): void {
    void this.provider.send({ to, ...content }).catch((error: unknown) => {
      const code = (error as { code?: unknown } | null)?.code;
      this.logger.error(
        `No se pudo enviar el correo "${template}" (${error instanceof Error ? error.name : 'error'}${typeof code === 'string' ? ` ${code}` : ''})`,
      );
    });
  }
}
