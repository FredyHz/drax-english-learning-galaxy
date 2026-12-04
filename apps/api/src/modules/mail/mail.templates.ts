export interface MailContent {
  subject: string;
  text: string;
  html: string;
}

export function escapeHtml(value: string): string {
  return value
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

function greeting(name: string): string {
  const clean = name.trim();
  return clean ? `Hola ${clean},` : 'Hola,';
}

interface Layout {
  title: string;
  paragraphs: string[];
  action?: { label: string; url: string };
  footer: string;
}

/** HTML con estilos en línea (los clientes de correo no admiten hojas de estilo externas). */
function renderHtml(layout: Layout): string {
  const paragraphs = layout.paragraphs
    .map(
      (paragraph) =>
        `<p style="margin:0 0 16px;font-size:16px;line-height:1.6;color:#d6def5;">${escapeHtml(paragraph)}</p>`,
    )
    .join('');

  const action = layout.action
    ? `<p style="margin:28px 0;"><a href="${escapeHtml(layout.action.url)}" style="display:inline-block;padding:14px 28px;background:#3b6cff;color:#ffffff;text-decoration:none;border-radius:12px;font-weight:700;font-size:16px;">${escapeHtml(layout.action.label)}</a></p>` +
      `<p style="margin:0 0 16px;font-size:13px;line-height:1.5;color:#8d99c0;">Si el botón no funciona, copia y pega este enlace en tu navegador:<br><span style="word-break:break-all;">${escapeHtml(layout.action.url)}</span></p>`
    : '';

  return (
    '<!doctype html><html lang="es"><head><meta charset="utf-8">' +
    '<meta name="viewport" content="width=device-width, initial-scale=1">' +
    `<title>${escapeHtml(layout.title)}</title></head>` +
    '<body style="margin:0;padding:24px;background:#0b1020;font-family:Arial,Helvetica,sans-serif;">' +
    '<table role="presentation" width="100%" cellspacing="0" cellpadding="0"><tr><td align="center">' +
    '<table role="presentation" width="560" cellspacing="0" cellpadding="0" style="max-width:560px;width:100%;background:#121a33;border-radius:16px;">' +
    '<tr><td style="padding:32px;">' +
    '<p style="margin:0 0 24px;font-size:24px;font-weight:700;color:#5b8cff;letter-spacing:1px;">WORKI</p>' +
    `<h1 style="margin:0 0 20px;font-size:22px;color:#ffffff;">${escapeHtml(layout.title)}</h1>` +
    paragraphs +
    action +
    `<p style="margin:24px 0 0;font-size:13px;line-height:1.5;color:#8d99c0;">${escapeHtml(layout.footer)}</p>` +
    '</td></tr></table></td></tr></table></body></html>'
  );
}

function renderText(layout: Layout): string {
  const lines = [...layout.paragraphs];
  if (layout.action) lines.push(`${layout.action.label}: ${layout.action.url}`);
  lines.push(layout.footer, 'WORKI — Haz ver tu rendimiento.');
  return lines.join('\n\n');
}

function build(subject: string, layout: Layout): MailContent {
  return { subject, text: renderText(layout), html: renderHtml(layout) };
}

export function buildVerificationEmail(input: {
  name: string;
  link: string;
  validity: string;
}): MailContent {
  return build('Verifica tu correo en WORKI', {
    title: 'Verifica tu correo',
    paragraphs: [
      greeting(input.name),
      'Gracias por crear tu cuenta en WORKI. Confirma que este correo es tuyo para terminar de configurarla.',
      `El enlace es válido por ${input.validity} y solo se puede usar una vez.`,
    ],
    action: { label: 'Verificar mi correo', url: input.link },
    footer: 'Si no creaste una cuenta en WORKI, puedes ignorar este mensaje.',
  });
}

export function buildPasswordResetEmail(input: {
  name: string;
  link: string;
  validity: string;
}): MailContent {
  return build('Restablece tu contraseña de WORKI', {
    title: 'Restablece tu contraseña',
    paragraphs: [
      greeting(input.name),
      'Recibimos una solicitud para restablecer la contraseña de tu cuenta de WORKI.',
      `El enlace es válido por ${input.validity} y solo se puede usar una vez. Al cambiar tu contraseña se cerrarán todas tus sesiones.`,
    ],
    action: { label: 'Elegir una contraseña nueva', url: input.link },
    footer: 'Si no fuiste tú, ignora este mensaje: tu contraseña actual no cambiará.',
  });
}

export function buildPasswordChangedEmail(input: { name: string }): MailContent {
  return build('Tu contraseña de WORKI fue cambiada', {
    title: 'Tu contraseña fue cambiada',
    paragraphs: [
      greeting(input.name),
      'Te avisamos que la contraseña de tu cuenta de WORKI acaba de cambiar y que cerramos todas tus sesiones abiertas.',
      'Si fuiste tú, no tienes que hacer nada más.',
    ],
    footer:
      'Si no reconoces este cambio, restablece tu contraseña de inmediato desde la pantalla de inicio de sesión.',
  });
}

export function buildAccountDeletedEmail(input: { name: string }): MailContent {
  return build('Tu cuenta de WORKI fue eliminada', {
    title: 'Tu cuenta fue eliminada',
    paragraphs: [
      greeting(input.name),
      'Confirmamos que tu cuenta de WORKI y los datos asociados a ella fueron eliminados a tu solicitud.',
      'Solo conservamos registros de seguridad que ya no están vinculados a tu identidad.',
      'Gracias por haber usado WORKI.',
    ],
    footer:
      'Si no solicitaste esta eliminación, contacta a soporte de inmediato. Si quieres volver, puedes crear una cuenta nueva cuando lo desees.',
  });
}
