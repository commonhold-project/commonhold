<?php
/**
 * From a booking system to the answers of the Universal Scheduling Protocol
 * (USP), version 2026-08-20. Nothing here needs WordPress.
 *
 * SPDX-License-Identifier: Apache-2.0
 *
 * @package Commonhold\Level1
 */

namespace Commonhold\Level1;

const USP_VERSION = '2026-08-20';
const MCP_VERSION = '2026-07-28';
const MCP_OLDER   = array( '2025-11-25', '2025-06-18' );
const MAX_DAYS    = 7;
const PAGE_SIZE   = 200;

/** A question that cannot be answered. The message starts with the code of USP. */
class Problem extends \Exception {}

/**
 * The part that every answer has.
 *
 * @param string $capability 'catalog' or 'availability'.
 */
function envelope( string $capability ): array {
	return array(
		'version'      => USP_VERSION,
		'capabilities' => array( 'dev.usp-protocol.services.' . $capability => array( array( 'version' => USP_VERSION ) ) ),
	);
}

/**
 * An amount such as 32.5000 in the smallest unit of the currency.
 *
 * @param mixed  $amount   A number, also as text.
 * @param string $currency The code of the currency.
 */
function minor( $amount, string $currency ): int {
	return is_numeric( $amount ) ? (int) round( (float) $amount * ( in_array( $currency, array( 'ISK', 'JPY', 'KRW' ), true ) ? 1 : 100 ) ) : 0;
}

/**
 * A service in the terms of USP.
 *
 * @param array  $service  What the booking system says; see sources in the readme.
 * @param string $business The identifier of the business.
 * @param string $currency The code of the currency.
 */
function service( array $service, string $business, string $currency ): array {
	$pricing = array( 'model' => 'variable', 'currency' => $currency );
	$amount  = minor( $service['price'], $currency );
	$low     = minor( $service['price_min'], $currency );
	$high    = minor( $service['price_max'], $currency );
	if ( $amount > 0 ) {
		$pricing = array( 'model' => 'fixed', 'amount' => $amount, 'currency' => $currency );
	} elseif ( $low > 0 && $high >= $low ) {
		$pricing['price_range'] = array( 'min' => $low, 'max' => $high );
	}
	// A price of nothing stays "variable": it can also mean that none was entered.
	$timing  = $amount > 0 ? $service['payment'] : 'at_service';
	$deposit = minor( $service['deposit'], $currency );
	if ( 'deposit_required' === $timing && $deposit > 0 ) {
		$pricing['deposit'] = array( 'type' => 'fixed', 'value' => $deposit );
	} elseif ( 'deposit_required' === $timing ) {
		$timing = 'at_booking';
	}

	$rules = array();
	foreach ( array( 'cancellation' => 'no_cancellation_after', 'rescheduling' => '' ) as $rule => $limit ) {
		$rules[ $rule ] = array( 'allowed' => $service[ $rule ]['allowed'] );
		if ( $limit && $service[ $rule ]['allowed'] && '' !== $service[ $rule ]['until'] ) {
			$rules[ $rule ][ $limit ] = $service[ $rule ]['until'];
		}
	}
	$result = array(
		'id'          => $service['id'],
		'business_id' => $business,
		'name'        => $service['name'],
		'type'        => 'appointment',
		'duration'    => array( 'fixed' => 'PT' . $service['minutes'] . 'M' ),
		'pricing'     => $pricing,
		'channel'     => array( 'type' => $service['visits'] ? 'at_buyer_location' : 'at_business_location' ),
		'policies'    => $rules + array(
			'confirmation_mode' => $service['approval'] ? 'manual' : 'auto',
			'requires_payment'  => true,
			'payment_timing'    => $timing,
		),
	);
	if ( '' !== $service['description'] ) {
		$result['description'] = array( 'plain' => $service['description'] );
	}
	return $result;
}

/**
 * The remark that goes with every service.
 */
function remark(): array {
	return array(
		'type'    => 'info',
		'code'    => 'online_rules_only',
		'content' => 'The rules for cancelling and rescheduling say what customers can do online. Ask the business about other ways, and about the price where none is given.',
	);
}

/**
 * The start and the end of the days that were asked for.
 *
 * @param array         $input What was asked.
 * @param \DateTimeZone $zone  The time zone of the business.
 * @return array{0: \DateTimeImmutable, 1: \DateTimeImmutable, 2: \DateTimeZone}
 * @throws Problem If the days cannot be read or are too many.
 */
function range( array $input, \DateTimeZone $zone ): array {
	$applied = $zone;
	if ( isset( $input['date_bounds_timezone'] ) ) {
		$name = $input['date_bounds_timezone'];
		if ( ! is_string( $name ) || ! in_array( $name, \DateTimeZone::listIdentifiers( \DateTimeZone::ALL_WITH_BC ), true ) ) {
			throw new Problem( 'validation_error: date_bounds_timezone is not a time zone such as Europe/Berlin.' );
		}
		$applied = new \DateTimeZone( $name );
	}
	$from = moment( $input['start_date'] ?? null, $applied, false );
	$to   = moment( $input['end_date'] ?? null, $applied, true );
	if ( ! $from || ! $to ) {
		throw new Problem( 'validation_error: start_date and end_date are days such as 2027-01-05, or times with an offset.' );
	}
	if ( $to <= $from ) {
		throw new Problem( 'validation_error: end_date is before start_date.' );
	}
	if ( $to > $from->modify( '+' . MAX_DAYS . ' days' ) ) {
		throw new Problem( 'range_too_wide: ask for at most ' . MAX_DAYS . ' days at a time.' );
	}
	return array( $from, $to, $applied );
}

/**
 * A day or a time with an offset as a moment, or null.
 *
 * @param mixed         $value What was asked.
 * @param \DateTimeZone $zone  The time zone for a day.
 * @param bool          $after Whether a day means its end.
 */
function moment( $value, \DateTimeZone $zone, bool $after ): ?\DateTimeImmutable {
	if ( ! is_string( $value ) || ! preg_match( '/^(\d{4})-(\d\d)-(\d\d)(?:[Tt](?:[01]\d|2[0-3]):[0-5]\d:[0-5]\d(?:\.\d{1,9})?(?:[Zz]|[+-](?:[01]\d|2[0-3]):[0-5]\d))?$/D', $value, $match ) || ! checkdate( (int) $match[2], (int) $match[3], (int) $match[1] ) ) {
		return null;
	}
	if ( strlen( $value ) > 10 ) {
		return new \DateTimeImmutable( $value );
	}
	return ( new \DateTimeImmutable( $value, $zone ) )->modify( $after ? '+1 day' : '+0 days' );
}

/**
 * The days of the business that a range touches.
 *
 * @param \DateTimeImmutable $from The start.
 * @param \DateTimeImmutable $to   The end, which is not part of the range.
 * @param \DateTimeZone      $zone The time zone of the business.
 * @return string[]
 */
function days( \DateTimeImmutable $from, \DateTimeImmutable $to, \DateTimeZone $zone ): array {
	$days = array();
	$last = $to->modify( '-1 second' )->setTimezone( $zone )->format( 'Y-m-d' );
	for ( $day = new \DateTimeImmutable( $from->setTimezone( $zone )->format( 'Y-m-d' ), $zone ); $day->format( 'Y-m-d' ) <= $last; $day = $day->modify( '+1 day' ) ) {
		$days[] = $day->format( 'Y-m-d' );
	}
	return $days;
}

/**
 * A free time in the terms of USP, or null if the clock skips it.
 *
 * @param array         $service The service.
 * @param array         $free    Day, minute of the day, and who and where.
 * @param \DateTimeZone $zone    The time zone of the business.
 */
function slot( array $service, array $free, \DateTimeZone $zone ): ?array {
	$clock = sprintf( '%02d:%02d', intdiv( $free['minute'], 60 ), $free['minute'] % 60 );
	if ( $free['minute'] < 0 || $free['minute'] >= 1440 ) {
		return null;
	}
	$start = new \DateTimeImmutable( $free['day'] . ' ' . $clock, $zone );
	if ( $start->format( 'H:i' ) !== $clock ) {
		return null;
	}
	$end    = $start->setTimestamp( $start->getTimestamp() + 60 * $service['minutes'] );
	$result = array(
		'id'         => implode( '-', array_filter( array( $service['id'], $start->format( 'Ymd\THi' ), $free['staff'], $free['location']['id'] ?? '' ), 'strlen' ) ),
		'service_id' => $service['id'],
		'start'      => $start->format( DATE_RFC3339 ),
		'end'        => $end->format( DATE_RFC3339 ),
		'duration'   => 'PT' . $service['minutes'] . 'M',
		'state'      => 'available',
	);
	if ( '' !== $free['staff'] ) {
		// Without the name: a member of staff did not agree to this.
		$result['resources'] = array( array( 'id' => $free['staff'], 'type' => 'staff' ) );
	}
	if ( $free['location'] ) {
		$result['location'] = $free['location'];
	}
	return $result;
}

/**
 * The answer to usp_availability_query.
 *
 * @param array              $input   What was asked.
 * @param array              $service The service.
 * @param callable           $source  Gets a service and a day and returns the free times.
 * @param \DateTimeZone      $zone    The time zone of the business.
 * @param \DateTimeImmutable $now     The present moment.
 * @throws Problem If the question cannot be answered.
 */
function availability( array $input, array $service, callable $source, \DateTimeZone $zone, \DateTimeImmutable $now ): array {
	list( $from, $to, $applied ) = range( $input, $zone );
	$skip = 0;
	if ( isset( $input['cursor'] ) ) {
		if ( ! is_string( $input['cursor'] ) || ! preg_match( '/^after-(\d{1,6})$/D', $input['cursor'], $match ) ) {
			throw new Problem( 'validation_error: cursor does not come from an earlier answer.' );
		}
		$skip = (int) $match[1];
	}
	$slots = array();
	foreach ( days( $from, $to, $zone ) as $day ) {
		if ( $day < $now->setTimezone( $zone )->format( 'Y-m-d' ) ) {
			continue;
		}
		foreach ( $source( $service, $day ) as $free ) {
			$slot = slot( $service, $free, $zone );
			if ( ! $slot || ( isset( $input['resource_id'] ) && $input['resource_id'] !== $free['staff'] ) || ( isset( $input['location_id'] ) && $free['location'] && $input['location_id'] !== $free['location']['id'] ) ) {
				continue;
			}
			$start = new \DateTimeImmutable( $slot['start'] );
			if ( $start >= $from && $start < $to && $start > $now ) {
				$slots[ $start->getTimestamp() . ' ' . $slot['id'] ] = $slot;
			}
		}
	}
	ksort( $slots, SORT_NATURAL );
	$more = count( $slots ) > $skip + PAGE_SIZE;
	return array(
		'usp'                          => envelope( 'availability' ),
		'service_id'                   => $service['id'],
		'applied_date_bounds_timezone' => $applied->getName(),
		'business_timezone'            => $zone->getName(),
		'slots'                        => array_slice( array_values( $slots ), $skip, PAGE_SIZE ),
		'pagination'                   => array( 'cursor' => $more ? 'after-' . ( $skip + PAGE_SIZE ) : null, 'has_more' => $more ),
	);
}

/**
 * The answer to usp_services_lookup.
 *
 * @param array $ids      The identifiers that were asked for.
 * @param array $services The services in the terms of USP.
 */
function lookup( array $ids, array $services ): array {
	$services = array_column( $services, null, 'id' );
	$found    = array();
	$messages = array( remark() );
	foreach ( array_values( $ids ) as $position => $id ) {
		$id = is_scalar( $id ) ? (string) $id : '';
		if ( isset( $services[ $id ] ) ) {
			$found[ $id ] = $services[ $id ];
		} else {
			$messages[] = array(
				'type'    => 'warning',
				'code'    => 'service_unresolved',
				'content' => 'There is no service with this identifier.',
				'path'    => '$.ids[' . $position . ']',
			);
		}
	}
	return array( 'usp' => envelope( 'catalog' ), 'services' => array_values( $found ), 'messages' => $messages );
}

/**
 * The host in a home page address, without www.
 *
 * @param string $home The address of the home page.
 */
function host( string $home ): string {
	return preg_replace( '/^www\./', '', strtolower( (string) parse_url( $home, PHP_URL_HOST ) ) );
}

/**
 * The Server Card, which says where the endpoint is.
 *
 * @param string $name     The name of the business.
 * @param string $home     The address of the home page.
 * @param string $endpoint The address of the endpoint.
 * @param string $version  The version of this plugin.
 */
function card( string $name, string $home, string $endpoint, string $version ): array {
	$text = 'Services and free appointments of ' . $name;
	return array(
		'$schema'     => 'https://static.modelcontextprotocol.io/schemas/v1/server-card.schema.json',
		'name'        => implode( '.', array_reverse( explode( '.', host( $home ) ) ) ) . '/appointments',
		'version'     => $version,
		'description' => (string) preg_replace( '/^(.{97}).{4,}$/us', '$1...', $text ),
		'websiteUrl'  => $home,
		'remotes'     => array(
			array(
				'type'                      => 'streamable-http',
				'url'                       => $endpoint,
				'supportedProtocolVersions' => array_merge( array( MCP_VERSION ), MCP_OLDER ),
			),
		),
	);
}

/**
 * The entry for the catalogue of level 0.
 *
 * @param string   $name    The name of the business.
 * @param string   $home    The address of the home page.
 * @param string   $address The address of the Server Card.
 * @param int      $updated When the entry changed last, as a Unix timestamp.
 * @param string[] $queries Search phrases.
 */
function entry( string $name, string $home, string $address, int $updated, array $queries ): array {
	return array(
		'identifier'            => 'urn:air:' . host( $home ) . ':appointments',
		'displayName'           => $name,
		'type'                  => 'application/mcp-server-card+json',
		'url'                   => $address,
		'updatedAt'             => gmdate( 'Y-m-d\TH:i:s\Z', $updated ),
		'representativeQueries' => $queries,
	);
}
