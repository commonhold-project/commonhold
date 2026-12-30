<?php
/**
 * Plugin Name:       Commonhold Level 1
 * Description:       Lets agents ask for your services and free appointments. Reads them from your booking plugin. Agents cannot book or change anything with it.
 * Version:           0.2.1
 * Requires at least: 6.9
 * Requires PHP:      7.4
 * Requires Plugins:  commonhold-level-0, mcp-adapter
 * Author:            The Commonhold contributors
 * License:           Apache-2.0
 * License URI:       https://www.apache.org/licenses/LICENSE-2.0
 * Text Domain:       commonhold-level-1
 *
 * SPDX-License-Identifier: Apache-2.0
 *
 * @package Commonhold\Level1
 */

namespace Commonhold\Level1;

use Commonhold\Level0;

defined( 'ABSPATH' ) || exit;

require_once __DIR__ . '/usp.php';
require_once __DIR__ . '/latepoint.php';

const VERSION    = '0.2.1';
const OPTION     = 'commonhold_level_1';
const PAGE       = 'commonhold-level-1';
const REST_SPACE = 'commonhold/v1';
const REST_ROUTE = 'appointments';
const PER_MINUTE = 120;
const TOOLS      = array(
	'commonhold/usp-services-list'      => 'usp_services_list',
	'commonhold/usp-services-get'       => 'usp_services_get',
	'commonhold/usp-services-lookup'    => 'usp_services_lookup',
	'commonhold/usp-availability-query' => 'usp_availability_query',
);

/** The tools of the endpoint: the name in WordPress and the name in USP. */
function tools(): array {
	/**
	 * Filters the tools of the endpoint, for example to add those of level 2.
	 *
	 * @param array $tools The tools.
	 */
	return apply_filters( 'commonhold_level_1_tools', TOOLS );
}

/** Whether another plugin has added a tool that books. */
function can_book(): bool {
	return in_array( 'usp_bookings_create', tools(), true );
}

// --- Where the answers come from -----------------------------------------------

/** The booking system: an array with the functions "services" and "free", or null. */
function source(): ?array {
	/**
	 * Filters the booking system that answers. The readme describes both functions.
	 *
	 * @param array|null $source The source.
	 */
	$source = apply_filters( 'commonhold_level_1_source', null );
	return is_array( $source ) && is_callable( $source['services'] ?? null ) && is_callable( $source['free'] ?? null ) ? $source : null;
}

/** The time zone of the website, or null if it is only an offset. */
function zone(): ?\DateTimeZone {
	$name = get_option( 'timezone_string' );
	return is_string( $name ) && in_array( $name, \DateTimeZone::listIdentifiers( \DateTimeZone::ALL_WITH_BC ), true ) ? new \DateTimeZone( $name ) : null;
}

/** What is still missing before agents can ask. */
function missing(): array {
	$source  = source();
	$missing = array();
	if ( ! function_exists( 'Commonhold\Level0\is_published' ) || ! Level0\is_published() ) {
		$missing[] = __( 'the published description of level 0', 'commonhold-level-1' );
	}
	if ( ! class_exists( '\WP\MCP\Transport\HttpTransport' ) ) {
		$missing[] = __( 'the plugin MCP Adapter', 'commonhold-level-1' );
	}
	if ( ! zone() ) {
		$missing[] = __( 'a time zone with the name of a city, under Settings → General', 'commonhold-level-1' );
	}
	if ( ! $source ) {
		$missing[] = __( 'a booking plugin that can be read. For LatePoint, switch on its Abilities API in its settings', 'commonhold-level-1' );
	} elseif ( function_exists( 'Commonhold\Level0\text' ) && ! $source['services']() ) {
		$missing[] = __( 'a service that your booking plugin shows to customers', 'commonhold-level-1' );
	}
	return $missing;
}

/** Whether the provider wants agents to ask and the plugin can answer. */
function is_open(): bool {
	return get_option( OPTION ) && function_exists( 'Commonhold\Level0\is_published' ) && Level0\is_published() && zone() && source();
}

/** The services in the terms of USP. */
function services(): array {
	$data = Level0\stored();
	return array_map(
		static function ( array $service ) use ( $data ): array {
			// The form of level 0 asks for the area only from those who go to their customers.
			return service( $service + array( 'visits' => '' !== $data['area'] ), host( home_url() ), $data['currency'] );
		},
		source()['services']()
	);
}

// --- The questions ---------------------------------------------------------------

/** Registers the category of the questions. */
function register_category(): void {
	wp_register_ability_category(
		'commonhold',
		array(
			'label'       => __( 'Questions of customers', 'commonhold-level-1' ),
			'description' => __( 'What agents of customers may ask without a login.', 'commonhold-level-1' ),
		)
	);
}
add_action( 'wp_abilities_api_categories_init', __NAMESPACE__ . '\register_category' );

/** Registers the four questions. The texts are for agents and stay in English. */
function register_questions(): void {
	// Not is_open(): the booking plugin may register what it offers after this.
	if ( ! get_option( OPTION ) ) {
		return;
	}
	$text      = array( 'type' => 'string', 'maxLength' => 200 );
	$questions = array(
		'services-list'      => array( 'List the services', 'Lists the services that can be booked, with duration, price in the smallest unit of the currency, and rules.', array(), array(), 'answer_list' ),
		'services-get'       => array( 'Get one service', 'Returns one service.', array( 'service_id' => $text ), array( 'service_id' ), 'answer_get' ),
		'services-lookup'    => array( 'Get several services', 'Returns the services with the given identifiers.', array( 'ids' => array( 'type' => 'array', 'items' => $text, 'minItems' => 1, 'maxItems' => 200 ) ), array( 'ids' ), 'answer_lookup' ),
		'availability-query' => array(
			'Find free appointments',
			'Returns the free appointments for a service. Ask for at most ' . MAX_DAYS . ' days at a time. A free appointment is not reserved. ' . ( can_book() ? 'usp_bookings_create books it.' : 'This server cannot book.' ),
			array(
				'service_id'           => array( 'description' => 'An identifier from usp_services_list.' ) + $text,
				'start_date'           => array( 'description' => 'The first day, such as 2027-01-05, or a time with an offset.' ) + $text,
				'end_date'             => array( 'description' => 'The last day, which is included, or a time with an offset.' ) + $text,
				'date_bounds_timezone' => array( 'description' => 'The time zone in which the days are meant, if not that of the business.' ) + $text,
				'resource_id'          => array( 'description' => 'Only this member of staff.' ) + $text,
				'location_id'          => array( 'description' => 'Only this location.' ) + $text,
				'cursor'               => array( 'description' => 'From the previous answer, to get the rest.' ) + $text,
			),
			array( 'service_id', 'start_date', 'end_date' ),
			'answer_availability',
		),
	);
	foreach ( $questions as $name => list( $label, $description, $properties, $required, $answer ) ) {
		$input = array( 'type' => 'object', 'properties' => $properties );
		$input = $required ? $input + array( 'required' => $required ) : $input + array( 'default' => array() );
		wp_register_ability(
			'commonhold/usp-' . $name,
			array(
				'label'               => $label,
				'description'         => $description,
				'category'            => 'commonhold',
				'input_schema'        => $input,
				'output_schema'       => array( 'type' => 'object' ),
				'execute_callback'    => static function ( $input = array() ) use ( $answer ) {
					try {
						return call_user_func( __NAMESPACE__ . '\\' . $answer, (array) $input );
					} catch ( Problem $problem ) {
						return new \WP_Error( strtok( $problem->getMessage(), ':' ), $problem->getMessage() );
					}
				},
				'permission_callback' => __NAMESPACE__ . '\is_open',
				'meta'                => array(
					'annotations'  => array( 'readonly' => true, 'destructive' => false, 'idempotent' => true ),
					'show_in_rest' => false,
				),
			)
		);
	}
}
add_action( 'wp_abilities_api_init', __NAMESPACE__ . '\register_questions' );

/** The answer to usp_services_list. */
function answer_list(): array {
	return array(
		'usp'        => envelope( 'catalog' ),
		'services'   => services(),
		'pagination' => array( 'cursor' => null, 'has_more' => false ),
		'messages'   => array( remark() ),
	);
}

/**
 * The answer to usp_services_get.
 *
 * @param array $input What was asked.
 * @throws Problem If there is no such service.
 */
function answer_get( array $input ): array {
	foreach ( services() as $service ) {
		if ( $service['id'] === $input['service_id'] ) {
			return array( 'usp' => envelope( 'catalog' ), 'service' => $service, 'messages' => array( remark() ) );
		}
	}
	throw new Problem( 'service_not_found: there is no service with this identifier. usp_services_list has them all.' );
}

/**
 * The answer to usp_services_lookup.
 *
 * @param array $input What was asked.
 */
function answer_lookup( array $input ): array {
	return lookup( $input['ids'], services() );
}

/**
 * The answer to usp_availability_query.
 *
 * @param array $input What was asked.
 * @throws Problem If the question cannot be answered.
 */
function answer_availability( array $input ): array {
	$source = source();
	foreach ( $source['services']() as $service ) {
		if ( $service['id'] === $input['service_id'] ) {
			return availability( $input, $service, $source['free'], zone(), new \DateTimeImmutable() );
		}
	}
	throw new Problem( 'service_not_found: there is no service with this identifier. usp_services_list has them all.' );
}

// --- The endpoint ------------------------------------------------------------------

/**
 * Gives the questions the names that USP has for them.
 *
 * @param string      $name    The name that the adapter chose.
 * @param \WP_Ability $ability The question.
 */
function tool_name( $name, $ability ) {
	return tools()[ $ability->get_name() ] ?? $name;
}
add_filter( 'mcp_adapter_tool_name', __NAMESPACE__ . '\tool_name', 10, 2 );

/**
 * Opens the endpoint. Everybody may ask, so it has only the tools named here.
 *
 * @param object $adapter The MCP Adapter.
 */
function open( $adapter ): void {
	if ( ! is_open() ) {
		return;
	}
	$name = Level0\stored()['name'];
	$adapter->create_server(
		PAGE,
		REST_SPACE,
		REST_ROUTE,
		$name,
		instructions(),
		VERSION,
		array( \WP\MCP\Transport\HttpTransport::class ),
		\WP\MCP\Infrastructure\ErrorHandling\NullMcpErrorHandler::class,
		\WP\MCP\Infrastructure\Observability\NullMcpObservabilityHandler::class,
		array_keys( tools() ),
		array(),
		array(),
		'__return_true'
	);
}
add_action( 'mcp_adapter_init', __NAMESPACE__ . '\open' );

/**
 * Refuses requests from the pages of other websites, as MCP requires, and too
 * many requests. The count is one for all, so no addresses are stored.
 *
 * @param mixed            $result  An earlier answer.
 * @param \WP_REST_Server  $server  The server.
 * @param \WP_REST_Request $request The request.
 */
function guard( $result, $server, $request ) {
	// WordPress ignores upper and lower case in a route, so this has to as well.
	if ( null !== $result || ! preg_match( '@^/' . REST_SPACE . '/' . REST_ROUTE . '/*$@i', $request->get_route() ) || ! is_open() ) {
		return $result;
	}
	$origin = $request->get_header( 'origin' );
	if ( null !== $origin && untrailingslashit( strtolower( $origin ) ) !== origin() ) {
		return new \WP_REST_Response( array( 'code' => 'origin_not_allowed', 'message' => 'Requests from other websites are not allowed.' ), 403 );
	}
	if ( requests_this_minute() > PER_MINUTE ) {
		return new \WP_REST_Response( array( 'code' => 'rate_limited', 'message' => 'Too many requests. Try again in a minute.' ), 429, array( 'Retry-After' => (string) ( 60 - time() % 60 ) ) );
	}
	return older( $request );
}
add_filter( 'rest_pre_dispatch', __NAMESPACE__ . '\guard', 10, 3 );

/**
 * Counts a request and says how many there were in this minute. The database
 * counts, because requests at the same time would overwrite each other's number.
 */
function requests_this_minute(): int {
	global $wpdb;
	$start = intdiv( time(), 60 ) * 1000000;
	// phpcs:disable WordPress.DB.DirectDatabaseQuery
	$wpdb->query( $wpdb->prepare( "INSERT INTO $wpdb->options (option_name, option_value, autoload) VALUES (%s, %d, 'off') ON DUPLICATE KEY UPDATE option_value = GREATEST(CAST(option_value AS UNSIGNED), %d) + 1", OPTION . '_count', $start + 1, $start ) );
	return (int) $wpdb->get_var( $wpdb->prepare( "SELECT option_value FROM $wpdb->options WHERE option_name = %s", OPTION . '_count' ) ) - $start;
	// phpcs:enable
}

/**
 * Lets clients with an earlier revision of MCP ask too. There, a session is
 * optional, but the adapter wants one and gives it only to users of the website
 * (https://github.com/WordPress/mcp-adapter/issues/507). This answers what comes
 * before the first question and hands on the questions in the newer form.
 * MCP allows to take a request without the header for one of an earlier client.
 *
 * @param \WP_REST_Request $request The request, which is changed.
 * @return \WP_REST_Response|null An answer, or null to go on.
 */
function older( \WP_REST_Request $request ): ?\WP_REST_Response {
	$body   = 'POST' === $request->get_method() ? json_decode( $request->get_body(), true ) : null;
	$method = is_array( $body ) ? ( $body['method'] ?? null ) : null;
	$params = is_array( $body ) && is_array( $body['params'] ?? null ) ? $body['params'] : array();
	$version = $request->get_header( 'mcp-protocol-version' );
	if ( ! is_string( $method ) || isset( $params['_meta']['io.modelcontextprotocol/protocolVersion'] ) || ( 'initialize' !== $method && null !== $version && ! in_array( $version, MCP_OLDER, true ) ) ) {
		return null;
	}
	if ( ! isset( $body['id'] ) ) {
		return new \WP_REST_Response( null, 202 );
	}
	$results = array(
		'ping'       => new \stdClass(),
		'initialize' => array(
			'protocolVersion' => in_array( $params['protocolVersion'] ?? null, MCP_OLDER, true ) ? $params['protocolVersion'] : MCP_OLDER[0],
			'capabilities'    => array( 'tools' => new \stdClass() ),
			'serverInfo'      => array( 'name' => Level0\stored()['name'], 'version' => VERSION ),
			'instructions'    => instructions(),
		),
	);
	if ( isset( $results[ $method ] ) ) {
		return new \WP_REST_Response( array( 'jsonrpc' => '2.0', 'id' => $body['id'], 'result' => $results[ $method ] ) );
	}
	$params['_meta'] = array(
		'io.modelcontextprotocol/protocolVersion'    => MCP_VERSION,
		'io.modelcontextprotocol/clientInfo'         => array( 'name' => 'earlier-client', 'version' => '0' ),
		'io.modelcontextprotocol/clientCapabilities' => new \stdClass(),
	);
	if ( empty( $params['arguments'] ) ) {
		$params['arguments'] = new \stdClass();
	}
	$request->set_header( 'mcp-protocol-version', MCP_VERSION );
	$request->set_header( 'mcp-method', $method );
	if ( is_string( $params['name'] ?? null ) ) {
		$request->set_header( 'mcp-name', $params['name'] );
	}
	$request->set_body( wp_json_encode( array( 'params' => $params ) + $body ) );
	return null;
}

/** What an agent is told about the endpoint. */
function instructions(): string {
	return 'Services and free appointments of ' . Level0\stored()['name'] . '. ' . ( can_book() ? 'Booking needs a proof of your key; ' . home_url( '/.well-known/usp' ) . ' says how.' : 'Nothing can be booked here.' );
}

/** The origin of this website, such as https://salon.example. */
function origin(): string {
	$parts = wp_parse_url( home_url() );
	return strtolower( $parts['scheme'] . '://' . $parts['host'] . ( isset( $parts['port'] ) ? ':' . $parts['port'] : '' ) );
}

/** Registers the address of the Server Card. */
function register_card(): void {
	register_rest_route(
		REST_SPACE,
		'/' . REST_ROUTE . '/server-card',
		array(
			'methods'             => 'GET',
			'permission_callback' => '__return_true',
			'callback'            => static function () {
				if ( ! is_open() ) {
					return new \WP_Error( 'rest_no_route', 'Not found.', array( 'status' => 404 ) );
				}
				return new \WP_REST_Response(
					card( Level0\stored()['name'], home_url( '/' ), rest_url( REST_SPACE . '/' . REST_ROUTE ), VERSION ),
					200,
					array(
						'Content-Type'  => 'application/mcp-server-card+json',
						'Cache-Control' => 'public, max-age=3600',
					)
				);
			},
		)
	);
}
add_action( 'rest_api_init', __NAMESPACE__ . '\register_card' );

/**
 * Adds the endpoint to the catalogue of level 0.
 *
 * @param array $catalogue The catalogue.
 */
function add_entry( $catalogue ) {
	if ( is_open() ) {
		$data                   = Level0\stored();
		$updated                = max( (int) get_option( OPTION ), (int) get_option( Level0\OPTION . '_updated' ) );
		$catalogue['entries'][] = entry( $data['name'], home_url( '/' ), rest_url( REST_SPACE . '/' . REST_ROUTE . '/server-card' ), $updated, Level0\queries( $data ) );
	}
	return $catalogue;
}
add_filter( 'commonhold_level_0_catalogue', __NAMESPACE__ . '\add_entry' );

// --- The settings ------------------------------------------------------------------

/** Registers the option: the moment when the endpoint was opened, or 0. */
function register(): void {
	register_setting(
		PAGE,
		OPTION,
		array(
			'type'              => 'integer',
			'show_in_rest'      => false,
			'sanitize_callback' => static function ( $value ): int {
				$opened = (int) get_option( OPTION );
				return $value ? ( $opened ? $opened : time() ) : 0;
			},
		)
	);
}
add_action( 'admin_init', __NAMESPACE__ . '\register' );

/** Adds the page to the settings menu. */
function menu(): void {
	$title = __( 'Questions of agents', 'commonhold-level-1' );
	add_options_page( $title, $title, 'manage_options', PAGE, __NAMESPACE__ . '\form' );
}
add_action( 'admin_menu', __NAMESPACE__ . '\menu' );

/** The page with the one switch. */
function form(): void {
	if ( ! current_user_can( 'manage_options' ) ) {
		return;
	}
	$missing = missing();
	echo '<div class="wrap"><h1>' . esc_html( get_admin_page_title() ) . '</h1>';
	echo '<p>' . esc_html__( 'Agents such as AI assistants can ask which services you offer and when you have time. The answers come from your booking plugin and are the same that your customers see there. Everybody can ask, without a login. The names of your staff are not given.', 'commonhold-level-1' ) . ' ' . ( can_book() ? esc_html__( 'Another plugin also lets agents book.', 'commonhold-level-1' ) : esc_html__( 'Nobody can book or change anything this way.', 'commonhold-level-1' ) ) . '</p>';
	if ( $missing ) {
		echo '<div class="notice notice-warning inline"><p>' . esc_html__( 'Agents cannot ask yet. Still missing:', 'commonhold-level-1' ) . '</p><ul class="ul-disc">';
		foreach ( $missing as $text ) {
			echo '<li>' . esc_html( $text ) . '</li>';
		}
		echo '</ul></div>';
	} elseif ( is_open() ) {
		echo '<div class="notice notice-success inline"><p>' . esc_html__( 'Agents can ask here:', 'commonhold-level-1' ) . ' <code>' . esc_html( rest_url( REST_SPACE . '/' . REST_ROUTE ) ) . '</code></p></div>';
	}
	echo '<form method="post" action="options.php">';
	settings_fields( PAGE );
	echo '<p><label><input type="checkbox" name="' . esc_attr( OPTION ) . '" value="1"' . checked( (bool) get_option( OPTION ), true, false ) . '> ' . esc_html__( 'Let agents ask for services and free appointments', 'commonhold-level-1' ) . '</label></p>';
	submit_button();
	echo '</form></div>';
}

/** Removes what the plugin stored. */
function uninstall(): void {
	delete_option( OPTION );
	delete_option( OPTION . '_count' );
}
register_uninstall_hook( __FILE__, __NAMESPACE__ . '\uninstall' );
