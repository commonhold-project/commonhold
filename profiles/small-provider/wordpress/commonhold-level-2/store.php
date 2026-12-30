<?php
/**
 * What the plugin has to remember: proofs that were used, answers to repeated
 * requests, and which key made which booking. Everything has an end.
 *
 * SPDX-License-Identifier: Apache-2.0
 *
 * @package Commonhold\Level2
 */

namespace Commonhold\Level2;

defined( 'ABSPATH' ) || exit;

// phpcs:disable WordPress.DB.DirectDatabaseQuery, WordPress.DB.PreparedSQL.InterpolatedNotPrepared -- a table of its own.

/** The name of the table. */
function table(): string {
	global $wpdb;
	return $wpdb->prefix . 'commonhold_level_2';
}

/** Creates the table. */
function create_table(): void {
	global $wpdb;
	require_once ABSPATH . 'wp-admin/includes/upgrade.php';
	dbDelta( 'CREATE TABLE ' . table() . " (\nname varchar(120) NOT NULL,\nowner varchar(43) NOT NULL DEFAULT '',\nexpires bigint unsigned NOT NULL,\nvalue longtext NOT NULL,\nPRIMARY KEY  (name),\nKEY owner (owner),\nKEY expires (expires)\n) " . $wpdb->get_charset_collate() . ';' );
}

/**
 * Remembers a name that may only be there once. The database decides, so that
 * two requests at the same moment cannot both succeed.
 *
 * @param string $name    The name.
 * @param int    $expires Until when.
 * @return bool Whether it is new.
 */
function once( string $name, int $expires ): bool {
	global $wpdb;
	return 1 === $wpdb->query( $wpdb->prepare( 'INSERT IGNORE INTO ' . table() . " (name, expires, value) VALUES (%s, %d, '')", $name, $expires ) );
}

/**
 * Stores a value.
 *
 * @param string $name    The name.
 * @param array  $value   The value.
 * @param int    $expires Until when.
 * @param string $owner   The key it counts for, if any.
 */
function put( string $name, array $value, int $expires, string $owner = '' ): bool {
	global $wpdb;
	return false !== $wpdb->replace( table(), array( 'name' => $name, 'owner' => $owner, 'expires' => $expires, 'value' => wp_json_encode( $value ) ), array( '%s', '%s', '%d', '%s' ) );
}

/**
 * Reads a value, or null.
 *
 * @param string $name The name.
 */
function get( string $name ): ?array {
	global $wpdb;
	$value = $wpdb->get_var( $wpdb->prepare( 'SELECT value FROM ' . table() . ' WHERE name = %s AND expires > %d', $name, time() ) );
	return is_string( $value ) ? json_decode( $value, true ) : null;
}

/**
 * How many entries there are.
 *
 * @param string      $kind  The start of their names.
 * @param string|null $owner Only those that count for this key.
 */
function count_of( string $kind, ?string $owner = null ): int {
	global $wpdb;
	return (int) $wpdb->get_var( $wpdb->prepare( 'SELECT COUNT(*) FROM ' . table() . ' WHERE name LIKE %s AND expires > %d AND (%d OR owner = %s)', $wpdb->esc_like( $kind ) . '%', time(), null === $owner ? 1 : 0, (string) $owner ) );
}

/**
 * All bookings that are not over. LatePoint asks for them many times in one
 * request, so they are kept until the lock is taken or one of them changes.
 *
 * @param bool $again Whether to read them again.
 * @return array[]
 */
function open_bookings( bool $again = false ): array {
	global $wpdb;
	static $found = null;
	if ( null !== $found && ! $again ) {
		return $found;
	}
	$found = array_map(
		static function ( string $value ): array {
			return json_decode( $value, true );
		},
		$wpdb->get_col( $wpdb->prepare( 'SELECT value FROM ' . table() . " WHERE name LIKE 'booking:%%' AND owner <> '' AND expires > %d", time() ) )
	);
	return $found;
}

/** Deletes what is over. */
function forget(): void {
	global $wpdb;
	$wpdb->query( $wpdb->prepare( 'DELETE FROM ' . table() . ' WHERE expires <= %d', time() ) );
}

/**
 * Takes the lock for bookings, or waits for it. The database gives it back
 * when the connection ends, so it cannot stay behind.
 *
 * @param int $seconds How long to wait.
 */
function lock( int $seconds ): bool {
	global $wpdb;
	$taken = '1' === (string) $wpdb->get_var( $wpdb->prepare( 'SELECT GET_LOCK(%s, %d)', lock_name(), $seconds ) );
	open_bookings( true );
	return $taken;
}

/** Gives the lock back. */
function unlock(): void {
	global $wpdb;
	$wpdb->get_var( $wpdb->prepare( 'SELECT RELEASE_LOCK(%s)', lock_name() ) );
}

/** The name of the lock. Several websites can share a database server. */
function lock_name(): string {
	return 'commonhold-' . md5( DB_NAME . ' ' . table() );
}
