<?php
/**
 * From the form to the files of level 0. Nothing here needs WordPress.
 *
 * SPDX-License-Identifier: Apache-2.0
 *
 * @package Commonhold\Level0
 */

namespace Commonhold\Level0;

const DAYS       = array( 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday' );
const CURRENCIES = array( 'EUR', 'CHF', 'GBP', 'USD', 'BGN', 'CAD', 'CZK', 'DKK', 'HUF', 'ISK', 'NOK', 'PLN', 'RON', 'SEK' );
const MAX_OFFERS = 100;
const MAX_LENGTH = 200;

/**
 * One line of plain text.
 *
 * @param mixed $value Anything that a form can send.
 */
function text( $value ): string {
	if ( ! is_scalar( $value ) ) {
		return '';
	}
	$value = preg_replace( '/[\p{C}\s]+/u', ' ', strip_tags( (string) $value ) );
	return trim( (string) preg_replace( '/^(.{' . MAX_LENGTH . '}).*$/us', '$1', (string) $value ) );
}

/**
 * The part of an array that is an array itself.
 *
 * @param mixed      $value Anything.
 * @param string|int $key   The key.
 */
function part( $value, $key ): array {
	return is_array( $value ) && isset( $value[ $key ] ) && is_array( $value[ $key ] ) ? $value[ $key ] : array();
}

/**
 * A price such as 32, 32.5 or 32,50 as a number with a point, or '' if it is none.
 *
 * @param string $value What was typed.
 */
function price( string $value ): string {
	if ( ! preg_match( '/^(\d{1,9})(?:[.,](\d{1,2}))?$/D', $value, $match ) ) {
		return '';
	}
	return $match[1] . '.' . str_pad( $match[2] ?? '', 2, '0' );
}

/**
 * The form in one fixed structure. Cleaning twice changes nothing.
 *
 * @param mixed    $input    What the form sent, or what was stored.
 * @param string[] $problems Receives a code for each value that was dropped.
 */
function clean( $input, array &$problems = array() ): array {
	$input = is_array( $input ) ? $input : array();
	$data  = array( 'publish' => ! empty( $input['publish'] ) );
	foreach ( array( 'kind', 'name', 'town', 'country', 'email', 'telephone', 'area', 'vat', 'currency' ) as $key ) {
		$data[ $key ] = text( $input[ $key ] ?? '' );
	}
	$data['country'] = strtoupper( $data['country'] );
	$checks          = array(
		'kind'      => '/^[A-Z][A-Za-z]+$/D',
		'country'   => '/^[A-Z]{2}$/D',
		'email'     => '/^[^\s@<>"]+@[^\s@<>"]+\.[^\s@<>"]+$/D',
		'telephone' => '/^\+?[\d\s().\/-]{5,}$/D',
	);
	foreach ( $checks as $key => $pattern ) {
		if ( '' !== $data[ $key ] && ! preg_match( $pattern, $data[ $key ] ) ) {
			$data[ $key ] = '';
			$problems[]   = $key;
		}
	}
	if ( ! in_array( $data['currency'], CURRENCIES, true ) ) {
		$data['currency'] = 'EUR';
	}

	$data['offers'] = array();
	foreach ( array_slice( part( $input, 'offers' ), 0, MAX_OFFERS ) as $offer ) {
		$name  = text( $offer['name'] ?? '' );
		$typed = text( $offer['price'] ?? '' );
		$price = price( $typed );
		if ( '' !== $typed && '' === $price ) {
			$problems[] = 'price';
		}
		if ( '' !== $name ) {
			$data['offers'][] = compact( 'name', 'price' );
		} elseif ( '' !== $typed ) {
			$problems[] = 'offer';
		}
	}

	$data['hours'] = array();
	foreach ( DAYS as $day ) {
		foreach ( array_slice( part( part( $input, 'hours' ), $day ), 0, 2 ) as $period ) {
			$opens  = text( $period['opens'] ?? '' );
			$closes = text( $period['closes'] ?? '' );
			$time   = '/^([01]\d|2[0-3]):[0-5]\d$/D';
			if ( preg_match( $time, $opens ) && preg_match( $time, $closes ) && $opens !== $closes ) {
				$data['hours'][ $day ][] = compact( 'opens', 'closes' );
			} elseif ( '' !== $opens . $closes ) {
				$problems[] = 'hours';
			}
		}
	}

	$queries         = $input['queries'] ?? array();
	$queries         = is_array( $queries ) ? $queries : preg_split( '/\R/', is_string( $queries ) ? $queries : '' );
	$data['queries'] = array_slice( array_values( array_unique( array_filter( array_map( __NAMESPACE__ . '\text', $queries ), 'strlen' ) ) ), 0, 5 );
	$problems        = array_values( array_unique( $problems ) );
	return $data;
}

/**
 * What is still missing before the files can be published.
 *
 * @param array  $data The cleaned form.
 * @param string $home The address of the home page.
 * @return string[]
 */
function missing( array $data, string $home ): array {
	$missing = array();
	foreach ( array( 'kind', 'name', 'town', 'country' ) as $key ) {
		if ( '' === $data[ $key ] ) {
			$missing[] = $key;
		}
	}
	if ( '' === $data['email'] . $data['telephone'] ) {
		$missing[] = 'contact';
	}
	if ( ! $data['offers'] ) {
		$missing[] = 'offers';
	}
	if ( 0 !== strpos( $home, 'https://' ) ) {
		$missing[] = 'https';
	}
	if ( 1 === count( $data['queries'] ) ) {
		$missing[] = 'queries';
	}
	return $missing;
}

/**
 * The description in schema.org terms.
 *
 * @param array  $data The cleaned form.
 * @param string $home The address of the home page.
 */
function description( array $data, string $home ): array {
	$result = array(
		'@context' => 'https://schema.org',
		'@type'    => $data['kind'],
		'@id'      => $home . '#business',
		'name'     => $data['name'],
		'url'      => $home,
		'address'  => array(
			'@type'           => 'PostalAddress',
			'addressLocality' => $data['town'],
			'addressCountry'  => $data['country'],
		),
	);
	foreach ( array( 'email' => 'email', 'telephone' => 'telephone', 'area' => 'areaServed', 'vat' => 'vatID' ) as $key => $term ) {
		if ( '' !== $data[ $key ] ) {
			$result[ $term ] = $data[ $key ];
		}
	}
	$hours = hours( $data );
	if ( $hours && 'Person' === $data['kind'] ) {
		// A person is no place, so the hours belong to the contact.
		$result['contactPoint'] = array( '@type' => 'ContactPoint' ) + array_intersect_key( $result, array( 'email' => 1, 'telephone' => 1 ) ) + array( 'hoursAvailable' => $hours );
	} elseif ( $hours ) {
		$result['openingHoursSpecification'] = $hours;
	}
	foreach ( $data['offers'] as $offer ) {
		$item = array(
			'@type'       => 'Offer',
			'itemOffered' => array( '@type' => 'Service', 'name' => $offer['name'] ),
		);
		if ( '' !== $offer['price'] ) {
			$item += array( 'price' => $offer['price'], 'priceCurrency' => $data['currency'] );
		}
		$result['makesOffer'][] = $item;
	}
	return $result;
}

/**
 * The hours, with the days that have the same ones together.
 *
 * @param array $data The cleaned form.
 */
function hours( array $data ): array {
	$groups = array();
	foreach ( $data['hours'] as $day => $periods ) {
		foreach ( $periods as $period ) {
			$groups[ $period['opens'] . $period['closes'] ][] = array( $day, $period );
		}
	}
	$result = array();
	foreach ( $groups as $group ) {
		$result[] = array(
			'@type'     => 'OpeningHoursSpecification',
			'dayOfWeek' => array_values( array_unique( array_column( $group, 0 ) ) ),
			'opens'     => $group[0][1]['opens'],
			'closes'    => $group[0][1]['closes'],
		);
	}
	return $result;
}

/**
 * Search phrases in the provider's own words, and so in its own language.
 *
 * @param array $data The cleaned form.
 * @return string[]
 */
function queries( array $data ): array {
	if ( $data['queries'] ) {
		return $data['queries'];
	}
	$names = array_slice( array_column( $data['offers'], 'name' ), 0, 4 );
	$names = array_values( array_unique( array_merge( $names, array( $data['name'] ) ) ) );
	return array_map(
		static function ( string $name ) use ( $data ): string {
			return $name . ' ' . $data['town'];
		},
		// An offer with the name of the business would leave a single phrase.
		count( $names ) > 1 ? $names : array( $data['name'], $data['name'] . ' ' . $data['country'] )
	);
}

/**
 * The catalogue with one entry, which points to the description.
 *
 * @param array  $data    The cleaned form.
 * @param string $home    The address of the home page.
 * @param string $address The address of the description.
 * @param int    $updated When the entry changed last, as a Unix timestamp.
 */
function catalogue( array $data, string $home, string $address, int $updated ): array {
	$host = preg_replace( '/^www\./', '', strtolower( (string) parse_url( $home, PHP_URL_HOST ) ) );
	return array(
		'specVersion' => '0.9',
		'host'        => array( 'displayName' => $data['name'] ),
		'entries'     => array(
			array(
				'identifier'            => 'urn:air:' . $host . ':business',
				'displayName'           => $data['name'],
				'type'                  => 'application/ld+json',
				'url'                   => $address,
				'updatedAt'             => gmdate( 'Y-m-d\TH:i:s\Z', $updated ),
				'representativeQueries' => queries( $data ),
			),
		),
	);
}
