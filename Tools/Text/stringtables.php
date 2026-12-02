<?php
if ($_SERVER['REQUEST_METHOD'] == 'POST') {
  if (array_key_exists('strtbl', $_FILES) && $_FILES['strtbl']['error'] == UPLOAD_ERR_OK) {
    $infile = $_FILES['strtbl']['name'];
    $string_table = file_get_contents($_FILES['strtbl']['tmp_name']);
    $table_size = parse_int($string_table) * 4 + 4;
    if ($table_size < strlen($string_table)) {
      // Leave old index out
      $string_table = substr($string_table, $table_size);
      // Collect new offsets
      $offset_table = [];
      $offset = 0;
      $offset_table[] = 0;
      $string_table_len = strlen($string_table);
      while ($offset < $string_table_len) {
        while (true) {
          $offset++;
          if ($offset >= $string_table_len) {
            $next = $string_table_len;
            break;

          } elseif (ord($string_table[$offset]) == 0) {
            $next = $offset + 1;
            break;

          }
        }
        if ($next < $string_table_len - 1) {
          $offset_table[] = $next;

        }
      }
      // Generate new index
      $offset_table_len = count($offset_table);
      $table_offset = $offset_table_len * 4 + 4;
      $table_file = uint32($offset_table_len).
        implode(array_map(fn($o): string => uint32($o + $table_offset), $offset_table)).
        $string_table;
      header('Content-Type: application/octet-stream');
      header("Content-Disposition: attachment; filename=\"$infile\"");
      header('Content-Length: ' . strlen($table_file));
      echo $table_file;

    } else {
      echo 'Error while parsing file.';

    }
  } else {
    echo 'Error while receiving file.';

  }
} else {
  echo <<<EOH
<html>
  <head>
    <meta charset="UTF-8">
    <title>String table offset fix</title>

  </head>
  <body>
    <p>
      <form action="{$_SERVER['PHP_SELF']}" method="post" enctype="multipart/form-data">
        <label for="strtbl">Select file:</label>
        <input type="file" name="strtbl">
        <input type="submit" value="Fix offsets">

     </form>
    </p>
  </body>
</html>
EOH;

}

function parse_int($num) {
  return ord($num[0]) |
    ord($num[1]) << 8 |
    ord($num[2]) << 16 |
    ord($num[3]) << 24;

}

function uint32($num) {
  return chr($num).
    chr($num >> 8).
    chr($num >> 16).
    chr($num >> 24);
}
