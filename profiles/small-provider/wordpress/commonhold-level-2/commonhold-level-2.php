<?php
/**
 * Plugin Name:       Commonhold Level 2
 * Description:       Lets agents book and cancel appointments that are paid on site. For trying out, on a test website.
 * Version:           0.1.0
 * Requires at least: 6.9
 * Requires PHP:      7.4
 * Requires Plugins:  commonhold-level-0, commonhold-level-1, mcp-adapter
 * Author:            The Commonhold contributors
 * License:           Apache-2.0
 * License URI:       https://www.apache.org/licenses/LICENSE-2.0
 * Text Domain:       commonhold-level-2
 *
 * SPDX-License-Identifier: Apache-2.0
 *
 * @package Commonhold\Level2
 */

namespace Commonhold\Level2;

use Commonhold\Level0;
use Commonhold\Level1;
use Commonhold\Level1\Problem;

defined( 'ABSPATH' ) || exit;

const OPTION       = 'commonhold_level_2';
const PAGE         = 'commonhold-level-2';
const FILE_PATH    = '.well-known/usp';
const SWEEP        = 'commonhold_level_2_sweep';
const PER_AGENT    = 3;
const PER_HOUR     = 10;
const HOURS_TO_SAY = 48;
const TOOLS        = array(
	'commonhold/usp-bookings-create' => 'usp_bookings_create',
	'commonhold/usp-bookings-get'    => 'usp_bookings_get',
	'commonhold/usp-bookings-cancel' => 'usp_bookings_cancel',
);

require_once __DIR__ . '/proof.php';
require_once __DIR__ . '/usp.php';
require_once __DIR__ . '/store.php';
require_once __DIR__ . '/latepoint.php';

// --- Whether agents can book ----------------------------------------------------

/** What the provider chose: whether agents may book, and whether each booking needs approval. */
function choice(): array {
	return (array) get_option( OPTION, array() ) + array( 'open' => false, 'approve' => true );
}

/** Whether the plugin for level 1 is there in a version that this one can extend. */
function has_level_1(): bool {
	return function_exists( 'Commonhold\Level1\tools' );
}

/** The booking system: an array with the functions "book", "read" and "cancel", or null. */
function source(): ?array {
	/**
	 * Filters the booking system that takes the bookings. The readme describes the functions.
	 *
	 * @param array|null $source The booking system.
	 */
	$source = apply_filters( 'commonhold_level_2_source', null );
	return is_array( $source ) && is_callable( $source['book'] ?? null ) && is_callable( $source['read'] ?? null ) && is_callable( $source['cancel'] ?? null ) ? $source : null;
}

/** Whether agents can book now. */
function is_open(): bool {
	return choice()['open'] && has_level_1() && function_exists( 'sodium_crypto_sign_verify_detached' ) && Level1\is_open() && source();
}

/** What is still missing before agents can book. */
function missing(): array {
	$missing = array();
	if ( ! has_level_1() || ! Level1\is_open() ) {
		$missing[] = __( 'level 1: agents have to be able to ask for free appointments', 'commonhold-level-2' );
	}
	if ( ! function_exists( 'sodium_crypto_sign_verify_detached' ) ) {
		$missing[] = __( 'the PHP extension sodium', 'commonhold-level-2' );
	}
	if ( ! source() ) {
		$missing[] = __( 'a booking plugin that can take bookings, such as LatePoint. LatePoint has to recognise customers by their email address', 'commonhold-level-2' );
	}
	return $missing;
}

/** The address of the USP file. Every proof has to name it. */
function audience(): string {
	return home_url( '/' . FILE_PATH );
}

/**
 * Says in the rules of every service that bookings need approval.
 *
 * @param array|null $source The booking system of level 1.
 */
function say_approval( $source ) {
	if ( is_array( $source ) && isset( $source['services'] ) && choice()['open'] && choice()['approve'] ) {
		$services           = $source['services'];
		$source['services'] = static function () use ( $services ): array {
			return array_map(
				static function ( array $service ): array {
					return array( 'approval' => true ) + $service;
				},
				$services()
			);
		};
	}
	return $source;
}
add_filter( 'commonhold_level_1_source', __NAMESPACE__ . '\say_approval', 100 );

// --- The tools --------------------------------------------------------------------

/**
 * Adds the tools to the endpoint of level 1.
 *
 * @param array $tools The tools.
 */
function add_tools( $tools ) {
	return choice()['open'] ? $tools + TOOLS : $tools;
}
add_filter( 'commonhold_level_1_tools', __NAMESPACE__ . '\add_tools' );

/** Registers the tools. The texts are for agents and stay in English. */
function register_tools(): void {
	if ( ! choice()['open'] || ! has_level_1() ) {
		return;
	}
	$text  = array( 'type' => 'string', 'maxLength' => 200 );
	$proof = array( '_meta' => array( 'type' => 'object', 'description' => 'usp.profile: the https address of your profile. usp.idempotency_key: a new UUID for every booking, and the same one when you repeat a request. usp.authorization: mechanism platform_key_pop, proof, and after booking also credential. See ' . audience() . '.' ) );
	$tools = array(
		'create' => array(
			'Book an appointment',
			'Books a free appointment for a person, who pays on site. Show the person the service, time, price and rules first, and book only if they agree. The booking may still need the approval of the business; status says so. Keep booking_scoped_credential: it is the only way to read or cancel the booking later.',
			array(
				'service_id' => array( 'description' => 'From usp_services_list.' ) + $text,
				'slot_id'    => array( 'description' => 'From usp_availability_query.' ) + $text,
				'buyer'      => array(
					'type'       => 'object',
					'properties' => array( 'first_name' => $text, 'last_name' => $text, 'email' => $text, 'phone_number' => $text ),
					'required'   => array( 'first_name', 'last_name', 'email' ),
				),
				'party_size' => array( 'type' => 'integer', 'description' => 'Only 1 is possible.' ),
				'notes'      => array( 'type' => 'string', 'maxLength' => 500, 'description' => 'What the person wants to tell the business.' ),
			),
			array( 'service_id', 'slot_id', 'buyer' ),
			array( 'readonly' => false, 'destructive' => false, 'idempotent' => false ),
		),
		'get'    => array(
			'Look up a booking',
			'Returns a booking that you made, with its present status.',
			array( 'booking_id' => $text ),
			array( 'booking_id' ),
			array( 'readonly' => true, 'destructive' => false, 'idempotent' => true ),
		),
		'cancel' => array(
			'Cancel a booking',
			'Cancels a booking that you made. Do this only if the person asks for it.',
			array( 'booking_id' => $text, 'reason' => $text ),
			array( 'booking_id' ),
			array( 'readonly' => false, 'destructive' => true, 'idempotent' => true ),
		),
	);
	foreach ( $tools as $name => list( $label, $description, $properties, $required, $annotations ) ) {
		wp_register_ability(
			'commonhold/usp-bookings-' . $name,
			array(
				'label'               => $label,
				'description'         => $description,
				'category'            => 'commonhold',
				'input_schema'        => array( 'type' => 'object', 'properties' => $properties + $proof, 'required' => $required ),
				'output_schema'       => array( 'type' => 'object' ),
				'execute_callback'    => static function () use ( $name ) {
					return perform( $name );
				},
				'permission_callback' => __NAMESPACE__ . '\is_open',
				'meta'                => array( 'annotations' => $annotations, 'show_in_rest' => false ),
			)
		);
	}
}
add_action( 'wp_abilities_api_init', __NAMESPACE__ . '\register_tools' );

/**
 * Keeps the arguments as they were sent. The proof covers them exactly, and
 * the adapter hands them on in a form where {} and [] look the same.
 *
 * @param mixed            $result  An earlier answer.
 * @param \WP_REST_Server  $server  The server.
 * @param \WP_REST_Request $request The request.
 */
function keep_arguments( $result, $server, $request ) {
	if ( is_endpoint( $request ) ) {
		$body = json_decode( $request->get_body() );
		sent( $body->params->arguments ?? null );
	}
	return $result;
}
add_filter( 'rest_pre_dispatch', __NAMESPACE__ . '\keep_arguments', 5, 3 );

/**
 * Whether a request goes to the endpoint of level 1.
 *
 * @param \WP_REST_Request $request The request.
 */
function is_endpoint( $request ): bool {
	return has_level_1() && 1 === preg_match( '@^/' . Level1\REST_SPACE . '/' . Level1\REST_ROUTE . '/*$@i', $request->get_route() );
}

/**
 * The arguments of this request, which are set once.
 *
 * @param mixed ...$set What was sent.
 */
function sent( ...$set ): ?\stdClass {
	static $arguments = null;
	if ( $set ) {
		$arguments = $set[0] instanceof \stdClass ? $set[0] : null;
	}
	return $arguments;
}

/**
 * Runs a tool. A result that the person can act on is an answer. Everything
 * else becomes an error of JSON-RPC in answer_error().
 *
 * @param string $name 'create', 'get' or 'cancel'.
 * @return array|\WP_Error
 */
function perform( string $name ) {
	try {
		$sent = sent();
		if ( ! $sent ) {
			throw new Problem( 'authentication_required: this only works through the endpoint for agents.' );
		}
		$input = json_decode( wp_json_encode( $sent ), true );
		return 'create' === $name ? create( $sent, $input ) : change( $name, $sent, $input );
	} catch ( Problem $problem ) {
		$error = rpc_error( $problem );
		if ( ! $error ) {
			return outcome( $problem );
		}
		failed( $error );
		return new \WP_Error( $error['data']['code'], $error['message'] );
	}
}

/**
 * The error of this request.
 *
 * @param array ...$set The error.
 */
function failed( array ...$set ): ?array {
	static $error = null;
	if ( $set ) {
		$error = $set[0];
	}
	return $error;
}

/**
 * Gives an error the form that USP asks for, with the code in data.code.
 *
 * @param mixed            $response The answer.
 * @param \WP_REST_Server  $server   The server.
 * @param \WP_REST_Request $request  The request.
 */
function answer_error( $response, $server, $request ) {
	$error = failed();
	if ( $error && is_endpoint( $request ) && $response instanceof \WP_REST_Response ) {
		$body = json_decode( $request->get_body() );
		$response->set_data( array( 'jsonrpc' => '2.0', 'id' => $body->id ?? null, 'error' => $error ) );
	}
	return $response;
}
add_filter( 'rest_post_dispatch', __NAMESPACE__ . '\answer_error', 10, 3 );

/**
 * Checks who asks. It returns the name of the key; the address that the agent
 * gives for itself is not checked, because it proves nothing.
 *
 * @param string      $tool       The tool in the terms of USP.
 * @param \stdClass   $sent       The arguments as they were sent.
 * @param array       $input      The same as an array.
 * @param string|null $credential The credential of the booking.
 * @param string|null $bound      The key that it belongs to.
 * @throws Problem If the proof does not hold.
 */
function agent( string $tool, \stdClass $sent, array $input, ?string $credential = null, ?string $bound = null ): string {
	$usp = is_array( $input['_meta']['usp'] ?? null ) ? $input['_meta']['usp'] : array();
	if ( empty( $usp['authorization'] ) ) {
		throw new Problem( 'authentication_required: this needs a proof of your key in _meta.usp.authorization. ' . audience() . ' says which ones are accepted.' );
	}
	$from  = agent_address( $usp['profile'] ?? null );
	$proof = verify( $usp['authorization']['proof'] ?? null, $tool, $sent, audience(), time(), $credential, $bound );
	if ( ! once( 'proof:' . hash( 'sha256', $proof['agent'] . "\n" . $proof['once'] ), time() + 3 * PROOF_WINDOW ) ) {
		throw new Problem( 'pop_proof_replayed: this proof was used before. Make a new one for every request.' );
	}
	// The first address that comes with a key stays with it. USP has no code of its own for this.
	$known = get( 'agent:' . $proof['agent'] );
	if ( $known && $known['profile'] !== $from ) {
		throw new Problem( 'authentication_required: this key came with another profile before.' );
	}
	if ( ! $known ) {
		put( 'agent:' . $proof['agent'], array( 'profile' => $from ), time() + DAY_IN_SECONDS );
	}
	return $proof['agent'];
}

/**
 * Runs something once for each idempotency key and gives the same answer again
 * when the request is repeated. The lock has to be held.
 *
 * @param string    $agent The name of the key.
 * @param \stdClass $sent  The arguments as they were sent.
 * @param array     $input The same as an array.
 * @param callable  $run   What to do.
 * @throws Problem If the same key comes with another request.
 */
function repeatable( string $agent, \stdClass $sent, array $input, callable $run ): array {
	$key = $input['_meta']['usp']['idempotency_key'] ?? null;
	if ( null === $key ) {
		return $run();
	}
	if ( ! is_string( $key ) || ! preg_match( '/^[\x21-\x7e]{8,100}$/D', $key ) ) {
		throw new Problem( 'validation_error: _meta.usp.idempotency_key has to be a UUID.' );
	}
	$name   = 'answer:' . hash( 'sha256', $agent . "\n" . $key );
	$digest = digest( $sent );
	$before = get( $name );
	if ( $before ) {
		if ( $before['digest'] !== $digest ) {
			throw new Problem( 'idempotency_conflict: this idempotency_key was used for another request.' );
		}
		return $before['answer'];
	}
	$answer = $run();
	put( $name, array( 'digest' => $digest, 'answer' => $answer ), time() + 25 * HOUR_IN_SECONDS );
	return $answer;
}

/**
 * The answer to usp_bookings_create.
 *
 * @param \stdClass $sent  The arguments as they were sent.
 * @param array     $input The same as an array.
 * @throws Problem If it cannot be booked.
 */
function create( \stdClass $sent, array $input ): array {
	$agent = agent( 'usp_bookings_create', $sent, $input );
	$buyer = buyer( $input['buyer'] ?? null );
	$notes = plain( $input['notes'] ?? null, 500 );
	if ( ! lock( 10 ) ) {
		throw new Problem( 'service_unavailable: many people are booking. Try again in a moment.' );
	}
	try {
		return repeatable(
			$agent,
			$sent,
			$input,
			static function () use ( $agent, $input, $buyer, $notes ): array {
				return book( $agent, $input, $buyer, $notes );
			}
		);
	} finally {
		unlock();
	}
}

/**
 * Makes the booking. The lock has to be held.
 *
 * @param string $agent The name of the key.
 * @param array  $input The arguments.
 * @param array  $buyer The person.
 * @param string $notes What the person wants to say.
 * @throws Problem If it cannot be booked.
 */
function book( string $agent, array $input, array $buyer, string $notes ): array {
	sweep();
	$asked   = $input['service_id'] ?? null;
	$service = array_column( Level1\source()['services'](), null, 'id' )[ is_string( $asked ) ? $asked : '' ] ?? null;
	$public  = array_column( Level1\services(), null, 'id' )[ is_string( $asked ) ? $asked : '' ] ?? null;
	if ( ! $service || ! $public ) {
		throw new Problem( 'service_not_found: there is no service with this identifier. usp_services_list has them all.' );
	}
	check_order( $input, $public, $service['payment'] );
	/**
	 * Filters how many bookings that are not over one key may have, and how many
	 * all agents together may make in an hour.
	 *
	 * @param int[] $limits The two numbers.
	 */
	list( $per_agent, $per_hour ) = apply_filters( 'commonhold_level_2_limits', array( PER_AGENT, PER_HOUR ) );
	if ( count_of( 'booking:', $agent ) >= $per_agent || count_of( 'made:' ) >= $per_hour ) {
		throw new Problem( 'rate_limited: too many bookings by agents. The person can still book on the website or by telephone.' );
	}
	$zone = Level1\zone();
	$free = find( $input['slot_id'] ?? null, $service, Level1\source()['free'], $zone, new \DateTimeImmutable() );
	if ( ! $free ) {
		throw new Problem( 'slot_unavailable: this time is not free. usp_availability_query has the free times.' );
	}

	$profile = $input['_meta']['usp']['profile'];
	$approve = 'manual' === $public['policies']['confirmation_mode'];
	$number  = source()['book']( $service['id'], $free, $buyer, trim( $notes . ' [Booked by an agent, which gives this address for itself: ' . $profile . ']' ), $approve );
	if ( ! $number ) {
		throw new Problem( 'slot_unavailable: this time is not free any more. usp_availability_query has the free times.' );
	}
	$slot       = Level1\slot( $service, $free, $zone );
	$end        = ( new \DateTimeImmutable( $slot['end'] ) )->getTimestamp();
	$credential = 'bsc_' . base64( random_bytes( 32 ) );
	$record     = array(
		'id'           => 'booking-' . $number,
		'number'       => $number,
		'agent'        => $agent,
		'credential'   => hash( 'sha256', $credential ),
		'until'        => $end,
		'service_id'   => $service['id'],
		'service_name' => $service['name'],
		'price'        => array_intersect_key( $public['pricing'], array( 'amount' => 0, 'currency' => 0 ) ),
		'buyer'        => $buyer,
		'notes'        => $notes,
		'mode'         => $approve ? 'manual' : 'auto',
		'created'      => time(),
		'decide'       => min( time() + HOURS_TO_SAY * HOUR_IN_SECONDS, ( new \DateTimeImmutable( $slot['start'] ) )->getTimestamp() ),
	);
	save( $record, true );
	once( 'made:' . $record['id'], time() + HOUR_IN_SECONDS );
	put( 'agent:' . $agent, array( 'profile' => $profile ), max( $end, time() ) + YEAR_IN_SECONDS );
	return array(
		'usp'                       => Level1\envelope( 'bookings' ),
		'booking'                   => booking( $record, source()['read']( $record['number'] ), $zone ),
		'booking_scoped_credential' => array(
			'value'      => $credential,
			'expires_at' => gmdate( DATE_RFC3339, $end ),
			'cnf'        => array( 'jkt' => $agent ),
		),
	);
}

/**
 * Stores what is known about a booking, until a month after it.
 *
 * @param array $record The booking.
 * @param bool  $open   Whether it still counts for its agent.
 */
function save( array $record, bool $open ): void {
	put( 'booking:' . $record['id'], $record, $record['until'] + MONTH_IN_SECONDS, $open ? $record['agent'] : '' );
	open_bookings( true );
}

/**
 * The answers to usp_bookings_get and usp_bookings_cancel.
 *
 * @param string    $name  'get' or 'cancel'.
 * @param \stdClass $sent  The arguments as they were sent.
 * @param array     $input The same as an array.
 * @throws Problem If the agent may not, or the booking cannot be cancelled.
 */
function change( string $name, \stdClass $sent, array $input ): array {
	$id         = is_string( $input['booking_id'] ?? null ) ? $input['booking_id'] : '';
	$credential = $input['_meta']['usp']['authorization']['credential'] ?? null;
	$record     = get( 'booking:' . $id );
	// The same words for all three, so that nobody can find out which bookings exist.
	if ( ! $record || ! is_string( $credential ) || ! hash_equals( $record['credential'], hash( 'sha256', $credential ) ) || time() > $record['until'] ) {
		throw new Problem( 'authentication_required: this needs the credential that came with this booking, in _meta.usp.authorization.credential. It ends with the appointment.' );
	}
	$agent = agent( 'usp_bookings_' . $name, $sent, $input, $credential, $record['agent'] );
	sweep();
	$read = static function () use ( $id ): array {
		$record = get( 'booking:' . $id );
		$state  = $record ? source()['read']( $record['number'] ) : null;
		if ( ! $state ) {
			throw new Problem( 'booking_not_found: the business has deleted this booking.' );
		}
		return array( 'usp' => Level1\envelope( 'bookings' ), 'booking' => booking( $record, $state, Level1\zone() ) );
	};
	if ( 'get' === $name ) {
		return $read();
	}
	$reason = plain( $input['reason'] ?? null, 200 );
	if ( ! lock( 10 ) ) {
		throw new Problem( 'service_unavailable: many people are booking. Try again in a moment.' );
	}
	try {
		return repeatable(
			$agent,
			$sent,
			$input,
			static function () use ( $read, $record, $reason ): array {
				if ( ! in_array( $read()['booking']['status'], array( 'pending', 'confirmed' ), true ) ) {
					throw new Problem( 'invalid_transition: this booking is over or was cancelled before.' );
				}
				if ( ! source()['cancel']( $record['number'], 'buyer' ) ) {
					throw new Problem( 'cancellation_not_allowed: it is too late to cancel this online, or the business does not allow it. Ask the business.' );
				}
				save( array( 'ended' => 'buyer' ) + $record, false );
				$answer = $read();
				if ( '' !== $reason ) {
					$answer['booking']['cancellation']['reason'] = $reason;
				}
				return $answer;
			}
		);
	} finally {
		unlock();
	}
}

/**
 * Ends requests that the business did not answer in time, closes bookings that
 * are over, and deletes what is not needed any more.
 */
function sweep(): void {
	if ( ! source() ) {
		return;
	}
	foreach ( open_bookings() as $record ) {
		$state = source()['read']( $record['number'] );
		if ( $state && 'pending' === $state['status'] && time() >= $record['decide'] && source()['cancel']( $record['number'], 'system' ) ) {
			$record['ended'] = 'system';
			$state           = null;
		}
		if ( ! $state || time() > $record['until'] || ! in_array( $state['status'], array( 'pending', 'confirmed' ), true ) ) {
			save( $record, false );
		}
	}
	forget();
}
add_action( SWEEP, __NAMESPACE__ . '\sweep' );

// --- The file at /.well-known/usp ---------------------------------------------------

/**
 * Serves the file.
 *
 * @param \WP $wp The request.
 */
function serve( \WP $wp ): void {
	if ( FILE_PATH !== $wp->request || ! is_open() ) {
		return;
	}
	$data = Level0\stored();
	status_header( 200 );
	header( 'Content-Type: application/json' );
	header( 'Access-Control-Allow-Origin: *' );
	header( 'Cache-Control: public, max-age=3600' );
	header( 'X-Content-Type-Options: nosniff' );
	echo wp_json_encode( profile( $data['name'], Level1\zone()->getName(), $data['currency'], rest_url( Level1\REST_SPACE . '/' . Level1\REST_ROUTE ) ), JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE );
	exit;
}
add_action( 'parse_request', __NAMESPACE__ . '\serve' );

// --- The settings ---------------------------------------------------------------------

/** Registers the option. */
function register(): void {
	register_setting(
		PAGE,
		OPTION,
		array(
			'type'              => 'array',
			'show_in_rest'      => false,
			'sanitize_callback' => static function ( $value ): array {
				return array( 'open' => ! empty( $value['open'] ), 'approve' => ! empty( $value['approve'] ) );
			},
		)
	);
}
add_action( 'admin_init', __NAMESPACE__ . '\register' );

/** Adds the page to the settings menu. */
function menu(): void {
	$title = __( 'Bookings by agents', 'commonhold-level-2' );
	add_options_page( $title, $title, 'manage_options', PAGE, __NAMESPACE__ . '\form' );
}
add_action( 'admin_menu', __NAMESPACE__ . '\menu' );

/** The page with the two switches. */
function form(): void {
	if ( ! current_user_can( 'manage_options' ) ) {
		return;
	}
	$missing = missing();
	$choice  = choice();
	echo '<div class="wrap"><h1>' . esc_html( get_admin_page_title() ) . '</h1>';
	echo '<div class="notice notice-info inline"><p>' . esc_html__( 'This plugin is for trying out on a test website. It was not tried with real customers.', 'commonhold-level-2' ) . '</p></div>';
	echo '<p>' . esc_html__( 'Agents such as AI assistants can book free appointments in your booking plugin, look up their own bookings and cancel them. Only services that are paid on site can be booked. An agent proves with a key that a booking is its own. It does not prove who it is or for whom it books, so a booking can be false.', 'commonhold-level-2' ) . '</p>';
	if ( $missing ) {
		echo '<div class="notice notice-warning inline"><p>' . esc_html__( 'Agents cannot book yet. Still missing:', 'commonhold-level-2' ) . '</p><ul class="ul-disc">';
		foreach ( $missing as $text ) {
			echo '<li>' . esc_html( $text ) . '</li>';
		}
		echo '</ul></div>';
	} elseif ( is_open() ) {
		echo '<div class="notice notice-success inline"><p>' . esc_html__( 'Agents can book. They find out how here:', 'commonhold-level-2' ) . ' <code>' . esc_html( audience() ) . '</code></p></div>';
	}
	echo '<form method="post" action="options.php">';
	settings_fields( PAGE );
	echo '<p><label><input type="checkbox" name="' . esc_attr( OPTION ) . '[open]" value="1"' . checked( $choice['open'], true, false ) . '> ' . esc_html__( 'Let agents book and cancel', 'commonhold-level-2' ) . '</label></p>';
	/* translators: %d: a number of hours. */
	$text = sprintf( __( 'Every booking by an agent needs my approval. The time is kept free of other bookings until then. Without an answer the booking is cancelled after %d hours.', 'commonhold-level-2' ), HOURS_TO_SAY );
	echo '<p><label><input type="checkbox" name="' . esc_attr( OPTION ) . '[approve]" value="1"' . checked( $choice['approve'], true, false ) . '> ' . esc_html( $text ) . '</label></p>';
	submit_button();
	echo '</form></div>';
}

/** Creates the table and starts the hourly check. */
function activate(): void {
	create_table();
	if ( ! wp_next_scheduled( SWEEP ) ) {
		wp_schedule_event( time() + HOUR_IN_SECONDS, 'hourly', SWEEP );
	}
}
register_activation_hook( __FILE__, __NAMESPACE__ . '\activate' );

/** Stops the hourly check. */
function deactivate(): void {
	wp_clear_scheduled_hook( SWEEP );
}
register_deactivation_hook( __FILE__, __NAMESPACE__ . '\deactivate' );

/** Removes what the plugin stored. The bookings stay in the booking plugin. */
function uninstall(): void {
	global $wpdb;
	delete_option( OPTION );
	$wpdb->query( 'DROP TABLE IF EXISTS ' . table() ); // phpcs:ignore WordPress.DB
}
register_uninstall_hook( __FILE__, __NAMESPACE__ . '\uninstall' );
