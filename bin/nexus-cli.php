<?php
declare(strict_types=1);

/**
 * CLI bridge between Python orchestrator and nexus-finance-operations (PHP).
 *
 * Usage:
 *   php bin/nexus-cli.php execute   '{"operation":"...","params":{...}}'
 *   php bin/nexus-cli.php compensate '{"operation":"...","context":"..."}'
 *
 * Requires: composer require azaharizaman/nexus-finance-operations
 */

// Autoload — adjust path to your vendor directory
$autoloadPaths = [
    __DIR__ . '/../vendor/autoload.php',
    __DIR__ . '/../../../vendor/autoload.php',
];

$autoloaded = false;
foreach ($autoloadPaths as $path) {
    if (file_exists($path)) {
        require $path;
        $autoloaded = true;
        break;
    }
}

if (!$autoloaded) {
    fwrite(STDERR, "ERROR: Composer autoload not found. Run 'composer install' or 'composer require azaharizaman/nexus-finance-operations'\n");
    exit(1);
}

// ----- Helpers -----

function jsonResponse(array $data, int $exitCode = 0): void
{
    echo json_encode($data, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE) . "\n";
    exit($exitCode);
}

function jsonError(string $message, int $exitCode = 1): void
{
    jsonResponse(['error' => $message, 'success' => false], $exitCode);
}

function parsePayload(string $raw): array
{
    $data = json_decode($raw, true);
    if (json_last_error() !== JSON_ERROR_NONE) {
        jsonError('Invalid JSON payload: ' . json_last_error_msg());
    }
    return $data;
}

// ----- Command routing -----

global $argv;
if (count($argv) < 3) {
    fwrite(STDERR, "Usage: php nexus-cli.php <execute|compensate> <json-payload>\n");
    exit(1);
}

$command = $argv[1];
$payload = parsePayload($argv[2]);

switch ($command) {
    case 'execute':
        handleExecute($payload);
        break;
    case 'compensate':
        handleCompensate($payload);
        break;
    default:
        jsonError("Unknown command: $command");
}

// ----- Command handlers -----

function handleExecute(array $payload): void
{
    $operation = $payload['operation'] ?? '';
    $params    = $payload['params'] ?? [];

    if (!$operation) {
        jsonError('Missing "operation" in payload');
    }

    try {
        $result = routeOperation($operation, $params);
        jsonResponse(['success' => true, 'operation' => $operation, 'result' => $result]);
    } catch (\Throwable $e) {
        jsonError($e->getMessage());
    }
}

function handleCompensate(array $payload): void
{
    $operation = $payload['operation'] ?? '';
    if (!$operation) {
        jsonError('Missing "operation" in payload');
    }
    // Compensation is a no-op in this bridge — actual rollback
    // happens inside nexus-finance-operations' Saga pattern.
    jsonResponse(['success' => true, 'operation' => $operation, 'compensated' => true]);
}

// ----- Operation routing -----
//
// Map operation strings to nexus coordinators/services.
// Extend this map as you add more operations.
//

function routeOperation(string $operation, array $params): array
{
    return match ($operation) {
        // Period operations
        'period.verify_open' => verifyPeriodOpen($params),
        'period.close'       => closePeriod($params),

        // Depreciation
        'depreciation.calculate'      => callNexus('depreciation', 'calculate', $params),
        'depreciation.validate'       => callNexus('depreciation', 'validate', $params),

        // GL Posting
        'gl.post_depreciation'   => callNexus('gl', 'postDepreciation', $params),
        'gl.post_allocated_costs' => callNexus('gl', 'postAllocatedCosts', $params),
        'gl.adjusting_entries'    => callNexus('gl', 'createAdjustingEntries', $params),

        // Cost allocation
        'cost_allocation.gather' => callNexus('cost_allocation', 'gather', $params),
        'cost_allocation.apply'  => callNexus('cost_allocation', 'apply', $params),
        'cost_allocation.prepare' => callNexus('cost_allocation', 'prepare', $params),

        // Asset
        'asset.register_depreciation' => callNexus('asset', 'registerDepreciation', $params),

        // Reconciliation
        'reconciliation.match'         => callNexus('reconciliation', 'match', $params),
        'reconciliation.discrepancies' => callNexus('reconciliation', 'discrepancies', $params),

        default => throw new \RuntimeException("Unknown operation: $operation"),
    };
}

// ----- Nexus integration stubs -----
//
// These stubs call into the actual nexus-finance-operations package.
// Replace the stub bodies with real coordinator/service calls once
// the package is installed.
//

function callNexus(string $domain, string $action, array $params): array
{
    // TODO: Replace with actual nexus coordinator calls, e.g.:
    //
    //   use Nexus\FinanceOperations\Coordinators\CashFlowCoordinator;
    //
    //   $coordinator = new CashFlowCoordinator($dataProvider, $service, $ruleEngine);
    //   $result = $coordinator->$action($params);
    //   return json_decode(json_encode($result), true);
    //
    // For now, return a stub acknowledging the operation:

    return [
        'domain'  => $domain,
        'action'  => $action,
        'status'  => 'stub',
        'run_id'  => $params['run_id'] ?? ('NX-' . bin2hex(random_bytes(6))),
        'message' => "Nexus operation '$domain.$action' executed (stub — replace with real coordinator call)",
    ];
}

function verifyPeriodOpen(array $params): array
{
    return [
        'period'     => $params['period'] ?? 'unknown',
        'is_open'    => true,
        'status'     => 'open',
    ];
}

function closePeriod(array $params): array
{
    return [
        'period'   => $params['period'] ?? 'unknown',
        'status'   => 'closed',
        'verified' => $params['verified_steps'] ?? [],
    ];
}
