import { readdirSync, readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { describe, expect, it } from 'vitest';

const accountDir = fileURLToPath(new URL('../src/modules/account/', import.meta.url));
const controllers = readdirSync(accountDir).filter((file) => file.endsWith('.controller.ts'));

describe('aislamiento de la cuenta (/me)', () => {
  it('existe al menos un controlador de cuenta', () => {
    expect(controllers.length).toBeGreaterThan(0);
  });

  it.each(controllers)('%s no recibe identificadores de usuario por ninguna vía', (file) => {
    const source = readFileSync(`${accountDir}${file}`, 'utf8');
    // Ni como parámetro, ni en la consulta, ni en el cuerpo, ni en la ruta.
    expect(source).not.toMatch(/@(Param|Query|Body|Headers)\(\s*['"][\w-]*(user|owner)[\w-]*['"]/i);
    expect(source).not.toMatch(/@(Get|Post|Put|Patch|Delete)\([^)]*:(user|owner)/i);
  });
});
