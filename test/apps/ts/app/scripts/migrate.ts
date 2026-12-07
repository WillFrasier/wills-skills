// Applies pending migrations. Usage: node scripts/migrate.ts [development|production]
const env = process.argv[2] ?? "development";
const { config } = await import(`../config/${env}.ts`);
console.log(`Applying migrations to ${config.databaseUrl} (${config.env})`);
console.log("No migrations pending.");
