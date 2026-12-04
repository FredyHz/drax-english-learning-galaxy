import { describe, expect, it } from 'vitest';
import { buildAccountDeletedEmail } from '../src/modules/mail/mail.templates';

describe('correo de cuenta eliminada', () => {
  it('confirma la eliminación y no contiene enlaces de acceso', () => {
    const mail = buildAccountDeletedEmail({ name: 'Ana' });
    expect(mail.subject).toContain('eliminada');
    expect(mail.text).toContain('Hola Ana,');
    expect(mail.text).not.toContain('#token=');
    expect(mail.html).not.toContain('<a ');
  });

  it('escapa el HTML del nombre', () => {
    const mail = buildAccountDeletedEmail({ name: '<script>alert(1)</script>' });
    expect(mail.html).not.toContain('<script>');
    expect(mail.html).toContain('&lt;script&gt;');
  });
});
