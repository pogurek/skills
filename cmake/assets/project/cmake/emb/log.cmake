# emb/log.cmake: levelled console messages, a JSON Lines log, and coded fatal errors.
#
# Origin: console levels and context are CMake's own message() levels (3.15), --log-level /
# CMAKE_MESSAGE_LOG_LEVEL (3.17) and CMAKE_MESSAGE_CONTEXT / --log-context (3.17).
# Origin: a machine-readable message list per build follows CMSIS-Toolbox cbuild-idx.yml `messages:`.
include_guard(GLOBAL)

# Every error code the framework can raise. emb_fatal() refuses codes that are not listed here,
# so the list in references/errors.md stays complete.
set(EMB_ERROR_CODES
  E101 E102 E103 E104 E105 E106 E107
  E201 E202 E203 E204 E205 E206 E207 E208
  E301 E302 E303 E304
  E401 E402 E403 E404 E405 E406 E407 E408
  E501 E502 E503
  E601 E602 E603 E604
  CACHE INTERNAL "emb error codes")

set(EMB_LOG_LEVELS ERROR WARNING NOTICE STATUS VERBOSE DEBUG TRACE CACHE INTERNAL "emb log levels")

set(EMB_JSON_LOG_LEVEL "VERBOSE" CACHE STRING
  "Most detailed level written to <build>/emb/log.jsonl (ERROR WARNING NOTICE STATUS VERBOSE DEBUG TRACE)")
set_property(CACHE EMB_JSON_LOG_LEVEL PROPERTY STRINGS ${EMB_LOG_LEVELS})

# Starts a new log for this configure run. Called once by emb_setup().
function(emb_log_init)
  if(NOT EMB_JSON_LOG_LEVEL IN_LIST EMB_LOG_LEVELS)
    message(FATAL_ERROR "[emb:E601] EMB_JSON_LOG_LEVEL is '${EMB_JSON_LOG_LEVEL}' - expected one of: ${EMB_LOG_LEVELS}")
  endif()
  set(file "${CMAKE_BINARY_DIR}/emb/log.jsonl")
  file(MAKE_DIRECTORY "${CMAKE_BINARY_DIR}/emb")
  file(WRITE "${file}" "")
  set_property(GLOBAL PROPERTY EMB_LOG_FILE "${file}")
endfunction()

# emb_log(<level> <message> [CODE <code>] [DATA <json-object>])
# Prints through message() (CMake filters by --log-level) and appends one JSON object per line to
# the log file when <level> is at or above EMB_JSON_LOG_LEVEL.
function(emb_log level text)
  cmake_parse_arguments(PARSE_ARGV 2 arg "" "CODE;DATA" "")
  if(NOT level IN_LIST EMB_LOG_LEVELS)
    message(FATAL_ERROR "[emb:E601] emb_log() level '${level}' - expected one of: ${EMB_LOG_LEVELS}")
  endif()
  set(console_level "${level}")
  if(level STREQUAL "ERROR")
    set(console_level "SEND_ERROR")
  endif()
  if(arg_CODE)
    message(${console_level} "[emb:${arg_CODE}] ${text}")
  else()
    message(${console_level} "${text}")
  endif()
  _emb_log_json("${level}" "${text}" "${arg_CODE}" "${arg_DATA}")
endfunction()

# emb_fatal(<code> <message> [DATA <json-object>])
# The one way the framework stops: logs the error as JSON, then FATAL_ERROR with the code.
function(emb_fatal code text)
  cmake_parse_arguments(PARSE_ARGV 2 arg "" "DATA" "")
  if(NOT code IN_LIST EMB_ERROR_CODES)
    message(FATAL_ERROR "[emb:E601] emb_fatal() was called with unknown code '${code}' for: ${text}")
  endif()
  _emb_log_json("ERROR" "${text}" "${code}" "${arg_DATA}")
  message(FATAL_ERROR "[emb:${code}] ${text}")
endfunction()

function(_emb_log_json level text code data)
  get_property(file GLOBAL PROPERTY EMB_LOG_FILE)
  if(NOT file)
    return()
  endif()
  list(FIND EMB_LOG_LEVELS "${level}" rank)
  list(FIND EMB_LOG_LEVELS "${EMB_JSON_LOG_LEVEL}" limit)
  if(rank GREATER limit)
    return()
  endif()
  list(JOIN CMAKE_MESSAGE_CONTEXT "." context)
  string(JSON value STRING_ENCODE "${level}")
  string(JSON line SET "{}" level "${value}")
  if(code)
    string(JSON value STRING_ENCODE "${code}")
    string(JSON line SET "${line}" code "${value}")
  endif()
  string(JSON value STRING_ENCODE "${context}")
  string(JSON line SET "${line}" context "${value}")
  string(JSON value STRING_ENCODE "${text}")
  string(JSON line SET "${line}" message "${value}")
  if(data)
    string(JSON line SET "${line}" data "${data}")
  endif()
  string(REGEX REPLACE "\n *" " " line "${line}")
  file(APPEND "${file}" "${line}\n")
endfunction()
